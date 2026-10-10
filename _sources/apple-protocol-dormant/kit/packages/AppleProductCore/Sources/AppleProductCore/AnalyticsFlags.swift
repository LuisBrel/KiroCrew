import Foundation

public struct AnalyticsEvent: Equatable, Sendable {
    public let name: String
    public let properties: [String: String]

    public init(name: String, properties: [String: String] = [:]) throws {
        guard name.range(of: "^[a-z][a-z0-9_]{1,63}$", options: .regularExpression) != nil else {
            throw ProductError.invalidInput(field: "analytics.name")
        }
        let forbidden = Set(["email", "password", "token", "free_text", "attachment_contents"])
        guard forbidden.isDisjoint(with: properties.keys.map { $0.lowercased() }) else {
            throw ProductError.invalidInput(field: "analytics.properties")
        }
        self.name = name
        self.properties = properties
    }
}

public actor NoOpAnalytics: AnalyticsClient {
    private var observed: [AnalyticsEvent] = []
    public init() {}
    public func record(_ event: AnalyticsEvent) async { observed.append(event) }
    public func recordedEvents() -> [AnalyticsEvent] { observed }
}

public actor MemoryFeatureFlags: FeatureFlagProvider {
    private var values: [String: Bool]
    public init(values: [String: Bool] = [:]) { self.values = values }
    public func isEnabled(_ key: String) async -> Bool { values[key] ?? false }
    public func set(_ key: String, enabled: Bool) { values[key] = enabled }
}
