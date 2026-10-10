import Foundation

public struct AccessibilityPolicy: Equatable, Sendable {
    public let minimumTarget: Double
    public let supportsReducedMotion: Bool
    public let hasTextAlternativeForCharts: Bool

    public init(minimumTarget: Double = AccessibilityMinimums.touchTarget, supportsReducedMotion: Bool = true, hasTextAlternativeForCharts: Bool = true) {
        self.minimumTarget = minimumTarget
        self.supportsReducedMotion = supportsReducedMotion
        self.hasTextAlternativeForCharts = hasTextAlternativeForCharts
    }

    public var isValid: Bool {
        minimumTarget >= AccessibilityMinimums.touchTarget && supportsReducedMotion && hasTextAlternativeForCharts
    }
}
