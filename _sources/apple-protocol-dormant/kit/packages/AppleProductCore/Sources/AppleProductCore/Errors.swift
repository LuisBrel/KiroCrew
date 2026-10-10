import Foundation

public enum ProductError: Error, Equatable, Sendable {
    case invalidInput(field: String)
    case unauthenticated
    case forbidden
    case notFound
    case conflict(localVersion: Int, remoteVersion: Int)
    case offline
    case rateLimited(retryAfterSeconds: Int?)
    case server(status: Int)
    case decoding
    case persistenceCorrupt
    case uploadRejected(reason: String)
    case canceled
    case notConfigured(capability: String)
}
