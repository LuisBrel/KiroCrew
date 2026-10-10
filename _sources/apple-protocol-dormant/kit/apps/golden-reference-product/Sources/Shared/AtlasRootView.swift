#if canImport(SwiftUI)
import SwiftUI
import AppleProductCore
import AppleProductUI

struct AtlasRootView: View {
    @Bindable var model: AtlasAppModel
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        Group {
            switch model.phase {
            case .launching, .loading:
                AccessibleLoadingState(String(localized: "Loading Atlas"))
            case .signedOut:
                AtlasLoginView(model: model)
            case .loaded, .offline:
                AtlasWorkspaceView(model: model)
            case .failed(let message):
                ErrorBanner(message: message) { Task { await model.launch() } }
            }
        }
        .animation(reduceMotion ? nil : .easeInOut(duration: 0.2), value: model.phase)
        .task { if model.phase == .launching { await model.launch() } }
    }
}

struct AtlasWorkspaceView: View {
    @Bindable var model: AtlasAppModel

    var body: some View {
        NavigationSplitView {
            List(selection: $model.selectedProjectID) {
                Section {
                    ForEach(model.filteredProjects) { project in
                        NavigationLink(value: project.id) {
                            VStack(alignment: .leading, spacing: 3) {
                                Text(project.name).font(.headline)
                                Text(project.summary).font(.caption).foregroundStyle(.secondary).lineLimit(2)
                            }
                        }
                        .accessibilityIdentifier("project.row.\(project.id.uuidString)")
                    }
                } header: { Text("Projects") }
            }
            .searchable(text: $model.searchText, prompt: "Search projects")
            .navigationTitle("Atlas")
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button("Settings", systemImage: "gear") { model.path.append(.settings) }
                        .accessibilityIdentifier("settings.button")
                }
            }
        } detail: {
            if let projectID = model.selectedProjectID,
               let project = model.projects.first(where: { $0.id == projectID }) {
                AtlasProjectView(model: model, project: project)
            } else {
                ContentUnavailableView("Select a project", systemImage: "folder", description: Text("Choose a project from the sidebar."))
            }
        }
        .overlay(alignment: .bottom) {
            if model.phase == .offline {
                Label("Offline — changes will sync later", systemImage: "wifi.slash")
                    .padding(10).background(.regularMaterial, in: Capsule())
                    .accessibilityIdentifier("offline.banner")
            }
        }
    }
}

struct AtlasProjectView: View {
    @Bindable var model: AtlasAppModel
    let project: Project
    @State private var newTask = ""

    var body: some View {
        List {
            Section("Tasks") {
                ForEach(model.tasksByProject[project.id, default: []]) { task in
                    Button {
                        Task { await model.markCompleted(task.id, in: project.id) }
                    } label: {
                        HStack {
                            Image(systemName: task.status == .completed ? "checkmark.circle.fill" : "circle")
                            VStack(alignment: .leading) {
                                Text(task.title)
                                if let dueAt = task.dueAt { Text(dueAt, style: .relative).font(.caption) }
                            }
                            Spacer()
                            Text(task.status.rawValue).font(.caption).foregroundStyle(.secondary)
                        }
                    }
                    .buttonStyle(.plain)
                    .accessibilityLabel(task.status == .completed ? "Completed, \(task.title)" : "Complete \(task.title)")
                    .accessibilityIdentifier("task.row.\(task.id.uuidString)")
                }
            }
            Section("Add task") {
                TextField("Task title", text: $newTask)
                    .textFieldStyle(.roundedBorder)
                    .accessibilityIdentifier("task.title.field")
                    .onSubmit { add() }
                ProductButton("Add task", role: .primary, systemImage: "plus", action: add)
                    .disabled(newTask.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                    .accessibilityIdentifier("task.add.button")
            }
        }
        .navigationTitle(project.name)
        .toolbar {
            ToolbarItem { Text("\(model.pendingMutationCount) pending").font(.caption).accessibilityIdentifier("sync.pending.count") }
        }
    }

    private func add() {
        let title = newTask; newTask = ""
        Task { await model.addTask(title: title, to: project.id) }
    }
}
#endif
