import SwiftUI

@main
struct FieldBriefApp: App {
    @StateObject private var store = DemoStore()
    var body: some Scene {
        WindowGroup {
            #if DEBUG
            if ProcessInfo.processInfo.arguments.contains("--design-gallery") {
                DesignGallery()
                    .preferredColorScheme(ProcessInfo.processInfo.arguments.contains("--gallery-dark") ? .dark : nil)
            } else {
                ContentView().environmentObject(store)
            }
            #else
            ContentView().environmentObject(store)
            #endif
        }
    }
}
