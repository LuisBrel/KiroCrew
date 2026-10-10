import SwiftUI

/// Reference-only standalone controls for the Debug gallery, not a second system toolbar.
/// The caller supplies real actions. Never use this as a job/card/report background.
struct FBGlassActions: View {
    @Environment(\.dynamicTypeSize) private var textSize
    let onInspect: () -> Void
    let onCompare: () -> Void

    var body: some View {
        if #available(iOS 26.0, *) {
            GlassEffectContainer(spacing: FBSpacing.md) {
                buttons.buttonStyle(.glass)
            }
        } else {
            buttons.buttonStyle(.bordered)
        }
    }
    private var buttons: some View {
        let layout = textSize.isAccessibilitySize
            ? AnyLayout(VStackLayout(alignment: .leading, spacing: FBSpacing.sm))
            : AnyLayout(HStackLayout(spacing: FBSpacing.sm))
        return layout {
            Button(action: onInspect) {
                Label("Inspect", systemImage: "magnifyingglass")
                    .frame(minHeight: FBLayout.minimumHitTarget)
            }
            .accessibilityIdentifier("gallery.inspect")
            Button(action: onCompare) {
                Label("Compare", systemImage: "square.on.square")
                    .frame(minHeight: FBLayout.minimumHitTarget)
            }
            .accessibilityIdentifier("gallery.compare")
        }
    }
}
