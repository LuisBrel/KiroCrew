#if canImport(SwiftUI)
import SwiftUI

public extension TypographyRole {
    var font: Font {
        switch self {
        case .display: .largeTitle.weight(.bold)
        case .title: .title2.weight(.semibold)
        case .headline: .headline
        case .body: .body
        case .callout: .callout
        case .label: .subheadline.weight(.medium)
        case .caption: .caption
        case .monospacedData: .body.monospacedDigit()
        }
    }
}

public extension SemanticColorToken {
    var color: Color {
        switch self {
        case .primaryText: .primary
        case .secondaryText: .secondary
        case .accent: .accentColor
        case .destructive: .red
        case .warning: .orange
        case .success: .green
        case .surface: Color.primary.opacity(0.04)
        case .groupedSurface: Color.primary.opacity(0.08)
        case .separator: Color.secondary.opacity(0.35)
        case .focusRing: .accentColor
        }
    }
}
#endif
