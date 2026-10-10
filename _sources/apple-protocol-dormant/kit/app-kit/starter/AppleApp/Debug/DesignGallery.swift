#if DEBUG
import SwiftUI

/// Synthetic design inspection only. No purchase, save, report or transmission is simulated.
struct DesignGallery: View {
    @Environment(\.dynamicTypeSize) private var textSize
    @State private var inspected = false
    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: FBSpacing.lg) {
                    FBStatePanel(
                        title: "Design reference only",
                        message: "Synthetic content. This gallery does not save jobs, import photos, generate reports or sell features.",
                        systemImage: "info.circle")
                        .accessibilityIdentifier("gallery.warning")
                    Text(textSize == .accessibility5 ? "Accessibility XXXL" : "System text size")
                        .font(.caption).foregroundStyle(.primary)
                        .accessibilityIdentifier("gallery.text.size")
                    FBContentCard {
                        Text("A clear record of the work")
                            .font(.title2.weight(.semibold))
                            .accessibilityAddTraits(.isHeader)
                        Text("Sample: door adjustment at a fictional workshop. Keep the note readable, and preserve the original evidence.")
                            .font(.body)
                            .fixedSize(horizontal: false, vertical: true)
                        FBStatusBadge(title: "Reference fixture — not saved", systemImage: "pencil")
                    }
                    FBContentCard {
                        FBStatePanel(title: "Photo could not be loaded",
                                     message: "The reference is still here. In the finished product, preserve the note and let the user retry or choose another image.",
                                     systemImage: "exclamationmark.triangle")
                    }
                    VStack(alignment: .leading, spacing: FBSpacing.sm) {
                        Text("Standalone control reference").font(.headline)
                            .accessibilityAddTraits(.isHeader)
                        Text("Native glass on iOS 26 or later; native bordered controls on older systems.")
                            .font(.subheadline).foregroundStyle(.primary)
                        FBGlassActions(onInspect: { inspected = true }, onCompare: { inspected = false })
                        Text(inspected ? "Reference action activated" : "No action performed")
                            .font(.subheadline)
                            .accessibilityIdentifier("gallery.action.result")
                    }
                    FBPrimaryAction(title: "Inspect component", systemImage: "checkmark.circle") {
                        inspected = true
                    }
                    .accessibilityIdentifier("gallery.primary")
                }
                .frame(maxWidth: FBLayout.readableWidth, alignment: .leading)
                .padding(FBSpacing.md)
                .frame(maxWidth: .infinity)
            }
            .background(FBColor.canvas)
            .navigationTitle("Design gallery")
        }
    }
}

#Preview("Reference • Light") { DesignGallery().preferredColorScheme(.light) }
#Preview("Reference • Dark") { DesignGallery().preferredColorScheme(.dark) }
#Preview("Reference • Largest text") { DesignGallery().dynamicTypeSize(.accessibility5) }
#Preview("Reference • RTL geometry only") {
    DesignGallery().environment(\.layoutDirection, .rightToLeft)
}
#endif
