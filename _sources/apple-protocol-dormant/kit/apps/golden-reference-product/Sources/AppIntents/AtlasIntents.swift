import AppIntents

struct AddAtlasTaskIntent: AppIntent {
    static let title: LocalizedStringResource = "Add Atlas Task"
    static let description = IntentDescription("Validates a reference task title; does not persist a task.")
    @Parameter(title: "Title") var title: String
    func perform() async throws -> some IntentResult & ProvidesDialog {
        guard !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { throw $title.needsValueError("Enter a task title.") }
        return .result(dialog: "Title validated. Open Atlas to create the task; this reference intent has not saved it.")
    }
}
struct AtlasShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] { AppShortcut(intent: AddAtlasTaskIntent(), phrases: ["Add a task in \(.applicationName)"], shortTitle: "Add Task", systemImageName: "plus.circle") }
}
