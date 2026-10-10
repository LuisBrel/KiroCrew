import Foundation

public actor MemoryProjectRepository: ProjectRepository {
    private var projectValues: [UUID: Project]
    private var taskValues: [UUID: TaskItem]

    public init(projects: [Project] = [], tasks: [TaskItem] = []) {
        projectValues = Dictionary(uniqueKeysWithValues: projects.map { ($0.id, $0) })
        taskValues = Dictionary(uniqueKeysWithValues: tasks.map { ($0.id, $0) })
    }

    public func projects() async throws -> [Project] {
        projectValues.values.sorted { $0.updatedAt > $1.updatedAt }
    }

    public func save(_ project: Project) async throws {
        guard !project.name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw ProductError.invalidInput(field: "project.name")
        }
        projectValues[project.id] = project
    }

    public func tasks(projectID: UUID) async throws -> [TaskItem] {
        taskValues.values.filter { $0.projectID == projectID }.sorted { lhs, rhs in
            if lhs.status == rhs.status { return lhs.updatedAt > rhs.updatedAt }
            return lhs.status.rawValue < rhs.status.rawValue
        }
    }

    public func save(_ task: TaskItem) async throws {
        guard projectValues[task.projectID] != nil else { throw ProductError.notFound }
        guard !task.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw ProductError.invalidInput(field: "task.title")
        }
        taskValues[task.id] = task
    }
}
