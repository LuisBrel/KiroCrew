import SwiftUI
import AppleProductCore

@main
struct AtlasWatchApp: App {
    var body: some Scene { WindowGroup { AtlasWatchSummary() } }
}

struct AtlasWatchSummary: View {
    private let tasks = ["Validate offline queue", "Review release evidence"]
    var body: some View {
        NavigationStack {
            List(tasks, id: \.self) { Label($0, systemImage: "circle") }
                .navigationTitle("Atlas")
                .accessibilityIdentifier("watch.task.list")
        }
    }
}
