import Foundation
import Observation
import AppleProductCore

@MainActor
@Observable
final class AtlasAppModel {
    enum Phase: Equatable { case launching, signedOut, loading, loaded, offline, failed(String) }

    private(set) var phase: Phase = .launching
    private(set) var projects: [Project] = []
    private(set) var tasksByProject: [UUID: [TaskItem]] = [:]
    private(set) var pendingMutationCount = 0
    var selectedProjectID: UUID?
    var searchText = ""
    var path: [AtlasDestination] = []
    var reducedMotion = false
    var featureFlags = MemoryFeatureFlags(values: ["task-reminders": true, "collaboration": true])

    private let analytics: any AnalyticsClient
    private var queue: OfflineQueue

    init(analytics: any AnalyticsClient = NoOpAnalytics(), queue: OfflineQueue = OfflineQueue()) {
        self.analytics = analytics
        self.queue = queue
    }

    func launch(arguments: [String] = ProcessInfo.processInfo.arguments) async {
        phase = .loading
        if arguments.contains("-reset-fixtures") { queue = OfflineQueue() }
        tasksByProject.removeAll()
        if arguments.contains("-expired-session") {
            phase = .signedOut
            return
        }
        let first = Project(id: UUID(uuidString: "00000000-0000-0000-0000-000000000101")!, name: "Atlas Launch", summary: "Golden-reference delivery")
        let second = Project(id: UUID(uuidString: "00000000-0000-0000-0000-000000000102")!, name: "Accessibility Audit", summary: "Cross-platform quality gates")
        projects = arguments.contains("-empty-database") ? [] : [first, second]
        tasksByProject[first.id] = [
            TaskItem(projectID: first.id, title: "Validate offline queue", status: .inProgress),
            TaskItem(projectID: first.id, title: "Review release evidence", status: .planned),
        ]
        selectedProjectID = projects.first?.id
        pendingMutationCount = await queue.snapshot().count
        phase = arguments.contains("-offline") ? .offline : .loaded
        if let event = try? AnalyticsEvent(name: "app_launch", properties: ["profile": "local_reference"]) { await analytics.record(event) }
    }

    func signIn(email: String, password: String) async {
        guard email.contains("@"), password.count >= 8 else {
            phase = .failed("Enter a valid email and at least eight password characters.")
            return
        }
        await launch()
    }

    func signOut() {
        projects.removeAll(); tasksByProject.removeAll(); selectedProjectID = nil; path.removeAll(); phase = .signedOut
    }

    func addTask(title: String, to projectID: UUID) async {
        let normalized = title.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !normalized.isEmpty else { return }
        let task = TaskItem(projectID: projectID, title: normalized, status: .planned)
        tasksByProject[projectID, default: []].insert(task, at: 0)
        let mutation = PendingMutation(kind: .create, resource: "tasks/\(task.id.uuidString)", payload: Data(normalized.utf8), idempotencyKey: "create-\(task.id.uuidString)")
        await queue.enqueue(mutation)
        pendingMutationCount = await queue.snapshot().count
        if let event = try? AnalyticsEvent(name: "task_created", properties: ["offline_queued": "true"]) { await analytics.record(event) }
    }

    func markCompleted(_ taskID: UUID, in projectID: UUID) async {
        guard let index = tasksByProject[projectID]?.firstIndex(where: { $0.id == taskID }), tasksByProject[projectID]?[index].status != .completed else { return }
        tasksByProject[projectID]?[index].status = .completed
        let task = tasksByProject[projectID]![index]
        await queue.enqueue(PendingMutation(kind: .update, resource: "tasks/\(task.id.uuidString)", payload: Data("completed".utf8), idempotencyKey: "complete-\(task.id.uuidString)-\(task.version)"))
        pendingMutationCount = await queue.snapshot().count
    }

    var filteredProjects: [Project] {
        let query = searchText.trimmingCharacters(in: .whitespacesAndNewlines)
        return query.isEmpty ? projects : projects.filter { $0.name.localizedStandardContains(query) || $0.summary.localizedStandardContains(query) }
    }
}

enum AtlasDestination: Hashable { case project(UUID), search, settings, account }
