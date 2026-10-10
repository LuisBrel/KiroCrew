import Foundation

public struct ProjectDTO: Codable, Sendable {
    public let id: UUID
    public let name: String
    public let summary: String
    public let updatedAt: Date
    public let version: Int

    public init(project: Project) {
        id = project.id
        name = project.name
        summary = project.summary
        updatedAt = project.updatedAt
        version = project.version
    }

    public func domain() -> Project {
        Project(id: id, name: name, summary: summary, updatedAt: updatedAt, version: version)
    }
}

public struct StoredTask: Codable, Sendable {
    public let identifier: String
    public let projectIdentifier: String
    public let title: String
    public let notes: String
    public let status: String
    public let dueTimestamp: Double?
    public let updatedTimestamp: Double
    public let version: Int

    public init(task: TaskItem) {
        identifier = task.id.uuidString
        projectIdentifier = task.projectID.uuidString
        title = task.title
        notes = task.notes
        status = task.status.rawValue
        dueTimestamp = task.dueAt?.timeIntervalSince1970
        updatedTimestamp = task.updatedAt.timeIntervalSince1970
        version = task.version
    }

    public func domain() throws -> TaskItem {
        guard let id = UUID(uuidString: identifier),
              let projectID = UUID(uuidString: projectIdentifier),
              let status = TaskStatus(rawValue: status) else {
            throw ProductError.persistenceCorrupt
        }
        return TaskItem(
            id: id, projectID: projectID, title: title, notes: notes, status: status,
            dueAt: dueTimestamp.map(Date.init(timeIntervalSince1970:)),
            updatedAt: Date(timeIntervalSince1970: updatedTimestamp), version: version
        )
    }
}
