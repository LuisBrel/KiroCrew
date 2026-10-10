import Foundation

public enum TypographyRole: String, CaseIterable, Sendable {
    case display, title, headline, body, callout, label, caption, monospacedData
}

public enum SpacingToken: Double, CaseIterable, Sendable {
    case hairline = 1
    case compact = 4
    case small = 8
    case medium = 12
    case standard = 16
    case large = 24
    case section = 32
    case spacious = 48
}

public enum RadiusToken: Double, CaseIterable, Sendable {
    case compact = 6
    case control = 10
    case container = 16
    case prominent = 24
}

public enum SemanticColorToken: String, CaseIterable, Sendable {
    case primaryText, secondaryText, accent, destructive, warning, success
    case surface, groupedSurface, separator, focusRing
}

public enum IconSizeToken: Double, CaseIterable, Sendable {
    case compact = 14
    case control = 18
    case standard = 22
    case prominent = 32
}

public struct ReadableWidth: Equatable, Sendable {
    public let minimum: Double
    public let ideal: Double
    public let maximum: Double
    public init(minimum: Double = 280, ideal: Double = 640, maximum: Double = 760) {
        precondition(minimum <= ideal && ideal <= maximum)
        self.minimum = minimum
        self.ideal = ideal
        self.maximum = maximum
    }
}

public enum AccessibilityMinimums {
    public static let touchTarget: Double = 44
    public static let pointerTarget: Double = 28
    public static let minimumTextContrast: Double = 4.5
    public static let minimumLargeTextContrast: Double = 3.0
}
