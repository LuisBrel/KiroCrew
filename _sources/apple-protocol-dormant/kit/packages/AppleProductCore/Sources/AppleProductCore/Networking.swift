import Foundation

public enum HTTPMethod: String, Sendable { case get = "GET", post = "POST", patch = "PATCH", delete = "DELETE" }

public struct HTTPRequest: Sendable {
    public let method: HTTPMethod
    public let path: String
    public let headers: [String: String]
    public let body: Data?

    public init(method: HTTPMethod, path: String, headers: [String: String] = [:], body: Data? = nil) {
        self.method = method
        self.path = path
        self.headers = headers
        self.body = body
    }
}

public struct HTTPResponse: Sendable {
    public let status: Int
    public let headers: [String: String]
    public let body: Data

    public init(status: Int, headers: [String: String] = [:], body: Data = Data()) {
        self.status = status
        self.headers = headers
        self.body = body
    }
}

public protocol HTTPTransport: Sendable {
    func send(_ request: HTTPRequest) async throws -> HTTPResponse
}

public actor APIClient {
    private let transport: any HTTPTransport
    private let encoder: JSONEncoder
    private let decoder: JSONDecoder

    public init(transport: any HTTPTransport) {
        self.transport = transport
        encoder = JSONEncoder()
        decoder = JSONDecoder()
        encoder.dateEncodingStrategy = .iso8601
        decoder.dateDecodingStrategy = .iso8601
    }

    public func request<Response: Decodable & Sendable>(
        _ type: Response.Type,
        method: HTTPMethod,
        path: String,
        body: (any Encodable & Sendable)? = nil,
        token: String? = nil,
        idempotencyKey: String? = nil
    ) async throws -> Response {
        guard path.hasPrefix("/"), !path.contains("..") else { throw ProductError.invalidInput(field: "path") }
        var headers = ["Accept": "application/json"]
        if let token { headers["Authorization"] = "Bearer \(token)" }
        if let idempotencyKey { headers["Idempotency-Key"] = idempotencyKey }
        let encodedBody: Data?
        if let body {
            headers["Content-Type"] = "application/json"
            encodedBody = try encoder.encode(AnyEncodable(body))
        } else {
            encodedBody = nil
        }
        let response = try await transport.send(HTTPRequest(method: method, path: path, headers: headers, body: encodedBody))
        switch response.status {
        case 200..<300:
            do { return try decoder.decode(Response.self, from: response.body) }
            catch { throw ProductError.decoding }
        case 401: throw ProductError.unauthenticated
        case 403: throw ProductError.forbidden
        case 404: throw ProductError.notFound
        case 409: throw ProductError.conflict(localVersion: 0, remoteVersion: 0)
        case 429: throw ProductError.rateLimited(retryAfterSeconds: response.headers["Retry-After"].flatMap(Int.init))
        default: throw ProductError.server(status: response.status)
        }
    }
}

private struct AnyEncodable: Encodable, @unchecked Sendable {
    private let encodeClosure: (Encoder) throws -> Void
    init(_ value: any Encodable) { encodeClosure = value.encode }
    func encode(to encoder: Encoder) throws { try encodeClosure(encoder) }
}
