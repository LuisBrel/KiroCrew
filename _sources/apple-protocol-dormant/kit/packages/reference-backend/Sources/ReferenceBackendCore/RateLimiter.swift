import Foundation

public actor RateLimiter {
    private var events: [String: [Date]] = [:]
    private let limit: Int
    private let window: TimeInterval

    public init(limit: Int = 120, window: TimeInterval = 60) {
        precondition(limit > 0 && window > 0)
        self.limit = limit
        self.window = window
    }

    public func check(identity: String, now: Date = .now) throws {
        var recent = (events[identity] ?? []).filter { $0 > now.addingTimeInterval(-window) }
        guard recent.count < limit else { throw BackendError.rateLimited }
        recent.append(now)
        events[identity] = recent
    }
}
