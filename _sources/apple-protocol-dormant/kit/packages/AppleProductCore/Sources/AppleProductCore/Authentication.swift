import Foundation

public struct AuthTokens: Codable, Equatable, Sendable {
    public let accessToken: String
    public let refreshToken: String
    public let expiresAt: Date

    public init(accessToken: String, refreshToken: String, expiresAt: Date) {
        self.accessToken = accessToken
        self.refreshToken = refreshToken
        self.expiresAt = expiresAt
    }
}

public struct AuthSession: Equatable, Sendable {
    public let user: User
    public let tokens: AuthTokens

    public init(user: User, tokens: AuthTokens) {
        self.user = user
        self.tokens = tokens
    }
}

public protocol AuthenticationAPI: Sendable {
    func register(email: String, password: String, displayName: String) async throws -> AuthSession
    func login(email: String, password: String) async throws -> AuthSession
    func refresh(refreshToken: String) async throws -> AuthSession
    func changePassword(current: String, replacement: String) async throws
    func deleteAccount() async throws
}

public enum AuthenticationState: Equatable, Sendable {
    case signedOut
    case restoring
    case signedIn(User)
    case expired
}

public actor AuthenticationStore {
    public private(set) var state: AuthenticationState = .signedOut
    private let api: any AuthenticationAPI
    private let tokenStore: any TokenStore
    private let clock: any Clock

    public init(api: any AuthenticationAPI, tokenStore: any TokenStore, clock: any Clock = SystemClock()) {
        self.api = api
        self.tokenStore = tokenStore
        self.clock = clock
    }

    public func restore() async throws {
        state = .restoring
        guard let tokens = try await tokenStore.load() else {
            state = .signedOut
            return
        }
        do {
            let session = tokens.expiresAt > clock.now() ? try await api.refresh(refreshToken: tokens.refreshToken) : try await api.refresh(refreshToken: tokens.refreshToken)
            try await accept(session)
        } catch {
            try? await tokenStore.clear()
            state = .expired
            throw error
        }
    }

    public func register(email: String, password: String, displayName: String) async throws {
        try Self.validate(email: email, password: password)
        try await accept(api.register(email: email, password: password, displayName: displayName))
    }

    public func login(email: String, password: String) async throws {
        try Self.validate(email: email, password: password)
        try await accept(api.login(email: email, password: password))
    }

    public func refresh() async throws {
        guard let tokens = try await tokenStore.load() else { throw ProductError.unauthenticated }
        try await accept(api.refresh(refreshToken: tokens.refreshToken))
    }

    public func logout() async throws {
        try await tokenStore.clear()
        state = .signedOut
    }

    public func changePassword(current: String, replacement: String) async throws {
        guard replacement.count >= 12 else { throw ProductError.invalidInput(field: "replacementPassword") }
        try await api.changePassword(current: current, replacement: replacement)
    }

    public func deleteAccount() async throws {
        try await api.deleteAccount()
        try await tokenStore.clear()
        state = .signedOut
    }

    private func accept(_ session: AuthSession) async throws {
        try await tokenStore.save(session.tokens)
        state = .signedIn(session.user)
    }

    private static func validate(email: String, password: String) throws {
        guard email.contains("@"), email.count <= 254 else { throw ProductError.invalidInput(field: "email") }
        guard password.count >= 12, password.count <= 256 else { throw ProductError.invalidInput(field: "password") }
    }
}

public actor MemoryTokenStore: TokenStore {
    private var value: AuthTokens?
    public init(value: AuthTokens? = nil) { self.value = value }
    public func load() async throws -> AuthTokens? { value }
    public func save(_ tokens: AuthTokens) async throws { value = tokens }
    public func clear() async throws { value = nil }
}
