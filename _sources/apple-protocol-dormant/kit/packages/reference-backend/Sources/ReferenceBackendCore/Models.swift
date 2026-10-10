import Foundation

public struct Account: Identifiable, Codable, Sendable {
    public let id: UUID
    public let email: String
    public var displayName: String
    public let passwordHash: PasswordHash
    public let createdAt: Date
}

public struct SessionTokens: Codable, Sendable {
    public let accessToken: String
    public let refreshToken: String
    public let expiresAt: Date
    public let user: AccountSummary
}

public struct AccountSummary: Identifiable, Codable, Sendable {
    public let id: UUID
    public let email: String
    public let displayName: String
}

public struct ProjectRecord: Identifiable, Codable, Equatable, Sendable {
    public let id: UUID
    public let ownerID: UUID
    public var name: String
    public var summary: String
    public var version: Int
    public var updatedAt: Date
}

public struct TaskRecord: Identifiable, Codable, Equatable, Sendable {
    public let id: UUID
    public let projectID: UUID
    public var title: String
    public var notes: String
    public var status: String
    public var dueAt: Date?
    public var version: Int
    public var updatedAt: Date
}

public struct ListEnvelope<Value: Codable & Sendable>: Codable, Sendable {
    public let items: [Value]
    public let nextCursor: String?
}

public struct ErrorEnvelope: Codable, Sendable {
    public let error: ErrorDetail
    public struct ErrorDetail: Codable, Sendable {
        public let code: String
        public let message: String
        public let requestID: String
    }
}

public enum BackendError: Error, Equatable, Sendable {
    case invalidInput(String)
    case unauthenticated
    case forbidden
    case notFound
    case conflict(String)
    case rateLimited
    case idempotencyMismatch
    case payloadTooLarge
}
