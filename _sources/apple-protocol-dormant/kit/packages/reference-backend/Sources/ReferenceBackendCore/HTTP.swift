import Foundation

public struct BackendRequest: Sendable {
    public let method: String
    public let target: String
    public let headers: [String: String]
    public let body: Data

    public init(method: String, target: String, headers: [String: String] = [:], body: Data = Data()) {
        self.method = method.uppercased()
        self.target = target
        self.headers = Dictionary(uniqueKeysWithValues: headers.map { ($0.key.lowercased(), $0.value) })
        self.body = body
    }
}

public struct BackendResponse: Sendable {
    public let status: Int
    public let headers: [String: String]
    public let body: Data

    public init(status: Int, headers: [String: String] = [:], body: Data = Data()) {
        self.status = status
        self.headers = headers
        self.body = body
    }
}

private struct RegisterInput: Codable { let email: String; let password: String; let displayName: String }
private struct LoginInput: Codable { let email: String; let password: String }
private struct RefreshInput: Codable { let refreshToken: String }
private struct CreateProjectInput: Codable { let name: String; let summary: String? }
private struct CreateTaskInput: Codable { let title: String; let notes: String? }
private struct StatusBody: Codable { let status: String; let version: String }

public struct BackendRouter: Sendable {
    private let store: AtlasStore
    private let limiter: RateLimiter

    public init(store: AtlasStore = AtlasStore(), limiter: RateLimiter = RateLimiter()) {
        self.store = store
        self.limiter = limiter
    }

    public func handle(_ request: BackendRequest) async -> BackendResponse {
        let requestID = sanitizedRequestID(request.headers["x-request-id"]) ?? UUID().uuidString
        do {
            guard request.body.count <= 1_000_000 else { throw BackendError.payloadTooLarge }
            let identity = request.headers["authorization"] ?? request.headers["x-forwarded-for"] ?? "anonymous"
            try await limiter.check(identity: identity)
            let components = URLComponents(string: "http://localhost\(request.target)")
            let path = components?.path ?? request.target
            let query = Dictionary(uniqueKeysWithValues: (components?.queryItems ?? []).compactMap { item in item.value.map { (item.name, $0) } })
            switch (request.method, path) {
            case ("GET", "/healthz"):
                return encoded(status: 200, StatusBody(status: "healthy", version: "1.0.0"), requestID: requestID)
            case ("GET", "/readyz"):
                return encoded(status: 200, StatusBody(status: "ready", version: "1.0.0"), requestID: requestID)
            case ("POST", "/v1/auth/register"):
                let input = try decode(RegisterInput.self, request.body)
                return encoded(status: 201, try await store.register(email: input.email, password: input.password, displayName: input.displayName), requestID: requestID)
            case ("POST", "/v1/auth/login"):
                let input = try decode(LoginInput.self, request.body)
                return encoded(status: 200, try await store.login(email: input.email, password: input.password), requestID: requestID)
            case ("POST", "/v1/auth/refresh"):
                let input = try decode(RefreshInput.self, request.body)
                return encoded(status: 200, try await store.refresh(input.refreshToken), requestID: requestID)
            case ("DELETE", "/v1/account"):
                let accountID = try await authorizedAccount(request)
                try await store.deleteAccount(accountID: accountID)
                return BackendResponse(status: 204, headers: responseHeaders(requestID), body: Data())
            case ("GET", "/v1/projects"):
                let accountID = try await authorizedAccount(request)
                let envelope = try await store.listProjects(ownerID: accountID, cursor: query["cursor"], limit: min(Int(query["limit"] ?? "50") ?? 50, 100))
                return encoded(status: 200, envelope, requestID: requestID)
            case ("POST", "/v1/projects"):
                let accountID = try await authorizedAccount(request)
                guard let key = request.headers["idempotency-key"] else { throw BackendError.invalidInput("idempotency-key") }
                let input = try decode(CreateProjectInput.self, request.body)
                let project = try await store.createProject(ownerID: accountID, name: input.name, summary: input.summary ?? "", idempotencyKey: key, payload: request.body)
                return encoded(status: 201, project, requestID: requestID)
            case ("GET", "/v1/search"):
                let accountID = try await authorizedAccount(request)
                guard let term = query["q"] else { throw BackendError.invalidInput("q") }
                return encoded(status: 200, try await store.search(ownerID: accountID, query: term), requestID: requestID)
            default:
                if let projectID = projectIdentifier(path: path, suffix: "/tasks") {
                    let accountID = try await authorizedAccount(request)
                    if request.method == "GET" {
                        return encoded(status: 200, try await store.listTasks(ownerID: accountID, projectID: projectID, cursor: query["cursor"], limit: min(Int(query["limit"] ?? "50") ?? 50, 100)), requestID: requestID)
                    }
                    if request.method == "POST" {
                        let input = try decode(CreateTaskInput.self, request.body)
                        return encoded(status: 201, try await store.createTask(ownerID: accountID, projectID: projectID, title: input.title, notes: input.notes ?? ""), requestID: requestID)
                    }
                }
                throw BackendError.notFound
            }
        } catch {
            return errorResponse(error, requestID: requestID)
        }
    }

    private func authorizedAccount(_ request: BackendRequest) async throws -> UUID {
        guard let raw = request.headers["authorization"], raw.hasPrefix("Bearer ") else { throw BackendError.unauthenticated }
        return try await store.authorize(String(raw.dropFirst(7)))
    }

    private func decode<Value: Decodable>(_ type: Value.Type, _ data: Data) throws -> Value {
        do { return try JSONDecoder.backend.decode(type, from: data) }
        catch { throw BackendError.invalidInput("json") }
    }

    private func encoded<Value: Encodable>(status: Int, _ value: Value, requestID: String) -> BackendResponse {
        do { return BackendResponse(status: status, headers: responseHeaders(requestID) | ["Content-Type": "application/json"], body: try JSONEncoder.backend.encode(value)) }
        catch { return errorResponse(BackendError.conflict("encoding"), requestID: requestID) }
    }

    private func errorResponse(_ error: Error, requestID: String) -> BackendResponse {
        let detail: (Int, String, String) = switch error {
        case BackendError.invalidInput(let field): (400, "invalid_input", "Invalid \(field).")
        case BackendError.unauthenticated: (401, "unauthenticated", "Authentication is required.")
        case BackendError.forbidden: (403, "forbidden", "The requested action is not allowed.")
        case BackendError.notFound: (404, "not_found", "The requested resource does not exist.")
        case BackendError.conflict(let reason): (409, "conflict", "The operation conflicts with current state: \(reason).")
        case BackendError.idempotencyMismatch: (409, "idempotency_mismatch", "The key was already used with a different payload.")
        case BackendError.rateLimited: (429, "rate_limited", "The request rate is too high.")
        case BackendError.payloadTooLarge: (413, "payload_too_large", "The request body exceeds the configured limit.")
        default: (500, "internal_error", "The request could not be completed.")
        }
        let envelope = ErrorEnvelope(error: .init(code: detail.1, message: detail.2, requestID: requestID))
        return BackendResponse(status: detail.0, headers: responseHeaders(requestID) | ["Content-Type": "application/json"], body: (try? JSONEncoder.backend.encode(envelope)) ?? Data())
    }

    private func responseHeaders(_ requestID: String) -> [String: String] { ["X-Request-ID": requestID, "Cache-Control": "no-store"] }

    private func sanitizedRequestID(_ raw: String?) -> String? {
        guard let raw, raw.count <= 128, raw.range(of: "^[A-Za-z0-9._:-]+$", options: .regularExpression) != nil else { return nil }
        return raw
    }

    private func projectIdentifier(path: String, suffix: String) -> UUID? {
        guard path.hasPrefix("/v1/projects/"), path.hasSuffix(suffix) else { return nil }
        let value = String(path.dropFirst("/v1/projects/".count).dropLast(suffix.count))
        return UUID(uuidString: value)
    }
}

private extension JSONEncoder {
    static var backend: JSONEncoder { let encoder = JSONEncoder(); encoder.dateEncodingStrategy = .iso8601; encoder.outputFormatting = [.sortedKeys]; return encoder }
}
private extension JSONDecoder {
    static var backend: JSONDecoder { let decoder = JSONDecoder(); decoder.dateDecodingStrategy = .iso8601; return decoder }
}
private func | <Key, Value>(lhs: [Key: Value], rhs: [Key: Value]) -> [Key: Value] {
    lhs.merging(rhs) { _, new in new }
}
