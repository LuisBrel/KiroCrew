import SwiftUI

/// An ordinary content surface. Do not turn evidence or report paper into Liquid Glass.
struct FBContentCard<Content: View>: View {
    private let content: Content
    init(@ViewBuilder content: () -> Content) { self.content = content() }
    var body: some View {
        VStack(alignment: .leading, spacing: FBSpacing.sm) { content }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(FBSpacing.md)
            .background(FBColor.surface, in: RoundedRectangle(cornerRadius: FBRadius.content))
    }
}

/// Label + symbol makes state understandable without color. Pass only a genuine state.
struct FBStatusBadge: View {
    let title: LocalizedStringKey
    let systemImage: String
    var body: some View {
        Label(title, systemImage: systemImage)
            .font(FBType.metadata.weight(.medium))
            .foregroundStyle(.primary)
            .fixedSize(horizontal: false, vertical: true)
            .accessibilityElement(children: .combine)
    }
}

/// A flexible, noninteractive explanation. The caller owns actual retry/recovery actions.
struct FBStatePanel: View {
    let title: LocalizedStringKey
    let message: LocalizedStringKey
    let systemImage: String
    var body: some View {
        VStack(alignment: .leading, spacing: FBSpacing.xs) {
            Label(title, systemImage: systemImage)
                .font(FBType.sectionTitle)
                .accessibilityAddTraits(.isHeader)
            Text(message)
                .font(FBType.body)
                .foregroundStyle(.primary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

/// A content action. Navigation toolbars should keep their own native button appearance.
struct FBPrimaryAction: View {
    let title: LocalizedStringKey
    let systemImage: String
    let action: () -> Void
    var body: some View {
        Button(action: action) {
            Label(title, systemImage: systemImage)
                .foregroundStyle(Color(uiColor: .systemBackground))
                .frame(minHeight: FBLayout.minimumHitTarget)
                .frame(maxWidth: .infinity)
                .fixedSize(horizontal: false, vertical: true)
        }
        .buttonStyle(.borderedProminent)
        .tint(Color(uiColor: .label))
    }
}
