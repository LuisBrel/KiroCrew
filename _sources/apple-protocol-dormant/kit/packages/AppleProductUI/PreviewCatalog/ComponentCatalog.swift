#if canImport(SwiftUI)
import SwiftUI
import AppleProductUI

struct ComponentCatalog: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var name = ""

    var body: some View {
        Form {
            Section("Buttons") {
                ProductButton { } label: { Label("Create project", systemImage: "plus") }
                ProductButton(role: .secondary) { } label: { Text("Secondary") }
                ProductButton(role: .destructive) { } label: { Text("Delete") }
            }
            Section("Forms") { ValidatedField("Name", text: $name, message: name.isEmpty ? "Name is required" : nil) }
            Section("States") {
                AccessibleLoadingState()
                ErrorBanner(message: "The project could not be loaded.") { }
            }
            Section("Environment") { Text("Reduced motion: \(reduceMotion ? "on" : "off")") }
        }
    }
}

#Preview("Light") { ComponentCatalog().preferredColorScheme(.light) }
#Preview("Dark accessibility size") { ComponentCatalog().preferredColorScheme(.dark).environment(\.dynamicTypeSize, .accessibility3) }
#Preview("Right to left") { ComponentCatalog().environment(\.layoutDirection, .rightToLeft) }
#endif
