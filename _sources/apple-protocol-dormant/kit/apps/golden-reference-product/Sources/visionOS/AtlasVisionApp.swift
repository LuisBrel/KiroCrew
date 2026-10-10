import SwiftUI

@main
struct AtlasVisionApp: App {
    @State private var model = AtlasAppModel()
    var body: some Scene {
        WindowGroup { AtlasRootView(model: model).frame(minWidth: 900, minHeight: 620) }
        ImmersiveSpace(id: "atlas-focus") { Text("Atlas uses a bounded, optional focus space.") }
    }
}
