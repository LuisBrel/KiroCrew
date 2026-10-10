import SwiftUI

@main
struct AtlasApp: App {
    @State private var model = AtlasAppModel()
    var body: some Scene {
        WindowGroup { AtlasRootView(model: model) }
            .commands { AtlasCommands(model: model) }
    }
}

struct AtlasCommands: Commands {
    let model: AtlasAppModel
    var body: some Commands {
        CommandMenu("Atlas") {
            Button("Search") { model.path.append(.search) }.keyboardShortcut("f", modifiers: [.command])
            Button("Settings") { model.path.append(.settings) }.keyboardShortcut(",", modifiers: [.command])
        }
    }
}
