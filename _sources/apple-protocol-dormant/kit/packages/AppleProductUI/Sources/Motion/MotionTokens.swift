import Foundation

public enum MotionRole: String, CaseIterable, Sendable {
    case immediateFeedback, stateChange, navigation, contentInsertion, progress, celebration

    public var durationRange: ClosedRange<Double> {
        switch self {
        case .immediateFeedback: 0.08...0.16
        case .stateChange: 0.16...0.28
        case .navigation: 0.22...0.40
        case .contentInsertion: 0.18...0.34
        case .progress: 0.40...1.20
        case .celebration: 0.35...0.80
        }
    }

    public func resolvedDuration(reduceMotion: Bool) -> Double {
        if reduceMotion {
            return switch self {
            case .progress: 0.2
            default: 0
            }
        }
        return durationRange.lowerBound
    }

    public var supportsReversal: Bool {
        self != .celebration && self != .progress
    }
}

public enum HapticRole: String, CaseIterable, Sendable {
    case selection, success, warning, error
}
