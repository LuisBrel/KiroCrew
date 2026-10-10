import SwiftUI

@main
struct AtlasMacApp: App {
    @State private var model = AtlasAppModel()
    var body: some Scene {
        WindowGroup { AtlasRootView(model: model).frame(minWidth: 760, minHeight: 520) }
        Settings { Text("Atlas Settings").padding().frame(width: 420, height: 260) }
    }
}
