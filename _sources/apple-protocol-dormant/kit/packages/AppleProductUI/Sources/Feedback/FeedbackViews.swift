#if canImport(SwiftUI)
import SwiftUI

public struct ErrorBanner: View {
    private let message: String
    private let retry: (@MainActor () -> Void)?

    public init(message: String, retry: (@MainActor () -> Void)? = nil) {
        self.message = message
        self.retry = retry
    }

    public var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: SpacingToken.standard.rawValue) {
            Image(systemName: "exclamationmark.triangle.fill").accessibilityHidden(true)
            Text(message).frame(maxWidth: .infinity, alignment: .leading)
            if let retry { Button("Retry", action: retry) }
        }
        .padding(SpacingToken.standard.rawValue)
        .background(SemanticColorToken.destructive.color.opacity(0.12), in: RoundedRectangle(cornerRadius: RadiusToken.control.rawValue))
        .accessibilityElement(children: .combine)
    }
}

public struct StatusBadge: View {
    private let label: String
    private let systemImage: String
    public init(_ label: String, systemImage: String) { self.label = label; self.systemImage = systemImage }
    public var body: some View {
        Label(label, systemImage: systemImage)
            .font(TypographyRole.caption.font.weight(.semibold))
            .padding(.horizontal, SpacingToken.small.rawValue)
            .padding(.vertical, SpacingToken.compact.rawValue)
            .background(.quaternary, in: Capsule())
    }
}
#endif
