import Foundation

public struct User: Identifiable, Codable, Hashable, Sendable {
    public let id: UUID
    public var email: String
    public var displayName: String

    public init(id: UUID = UUID(), email: String, displayName: String) {
        self.id = id
        self.email = email
        self.displayName = displayName
    }
}

public struct Project: Identifiable, Codable, Hashable, Sendable {
    public let id: UUID
    public var name: String
    public var summary: String
    public var updatedAt: Date
    public var version: Int

    public init(id: UUID = UUID(), name: String, summary: String = "", updatedAt: Date = .now, version: Int = 1) {
        self.id = id
        self.name = name
        self.summary = summary
        self.updatedAt = updatedAt
        self.version = version
    }
}

public enum TaskStatus: String, Codable, CaseIterable, Sendable {
    case backlog, planned, inProgress, blocked, completed
}

public struct TaskItem: Identifiable, Codable, Hashable, Sendable {
    public let id: UUID
    public let projectID: UUID
    public var title: String
    public var notes: String
    public var status: TaskStatus
    public var dueAt: Date?
    public var assigneeID: UUID?
    public var updatedAt: Date
    public var version: Int

    public init(
        id: UUID = UUID(), projectID: UUID, title: String, notes: String = "",
        status: TaskStatus = .backlog, dueAt: Date? = nil, assigneeID: UUID? = nil,
        updatedAt: Date = .now, version: Int = 1
    ) {
        self.id = id
        self.projectID = projectID
        self.title = title
        self.notes = notes
        self.status = status
        self.dueAt = dueAt
        self.assigneeID = assigneeID
        self.updatedAt = updatedAt
        self.version = version
    }
}

public struct Comment: Identifiable, Codable, Hashable, Sendable {
    public let id: UUID
    public let taskID: UUID
    public let authorID: UUID
    public var body: String
    public let createdAt: Date

    public init(id: UUID = UUID(), taskID: UUID, authorID: UUID, body: String, createdAt: Date = .now) {
        self.id = id
        self.taskID = taskID
        self.authorID = authorID
        self.body = body
        self.createdAt = createdAt
    }
}

public struct Attachment: Identifiable, Codable, Hashable, Sendable {
    public let id: UUID
    public let taskID: UUID
    public var fileName: String
    public var mediaType: String
    public var byteCount: Int
    public var remoteURL: URL?

    public init(id: UUID = UUID(), taskID: UUID, fileName: String, mediaType: String, byteCount: Int, remoteURL: URL? = nil) {
        self.id = id
        self.taskID = taskID
        self.fileName = fileName
        self.mediaType = mediaType
        self.byteCount = byteCount
        self.remoteURL = remoteURL
    }
}

public struct Page<Element: Sendable>: Sendable {
    public let items: [Element]
    public let nextCursor: String?

    public init(items: [Element], nextCursor: String?) {
        self.items = items
        self.nextCursor = nextCursor
    }
}
