import Foundation

public protocol Clock: Sendable {
    func now() -> Date
}

public struct SystemClock: Clock {
    public init() {}
    public func now() -> Date { Date() }
}

public struct FixedClock: Clock {
    public let value: Date
    public init(_ value: Date) { self.value = value }
    public func now() -> Date { value }
}

public protocol UUIDGenerating: Sendable {
    func next() -> UUID
}

public struct SystemUUIDGenerator: UUIDGenerating {
    public init() {}
    public func next() -> UUID { UUID() }
}

public protocol TokenStore: Sendable {
    func load() async throws -> AuthTokens?
    func save(_ tokens: AuthTokens) async throws
    func clear() async throws
}

public protocol AnalyticsClient: Sendable {
    func record(_ event: AnalyticsEvent) async
}

public protocol FeatureFlagProvider: Sendable {
    func isEnabled(_ key: String) async -> Bool
}

public protocol ProjectRepository: Sendable {
    func projects() async throws -> [Project]
    func save(_ project: Project) async throws
    func tasks(projectID: UUID) async throws -> [TaskItem]
    func save(_ task: TaskItem) async throws
}
