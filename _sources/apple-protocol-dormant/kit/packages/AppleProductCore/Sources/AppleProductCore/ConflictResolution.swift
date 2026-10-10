import Foundation

public enum ConflictResolution<Value: Sendable>: Sendable {
    case useLocal(Value)
    case useRemote(Value)
    case merged(Value)
    case requiresUserChoice(local: Value, remote: Value)
}

public enum TaskConflictResolver {
    public static func resolve(base: TaskItem, local: TaskItem, remote: TaskItem) -> ConflictResolution<TaskItem> {
        if local == remote { return .merged(local) }
        if local.version == base.version, remote.version > base.version { return .useRemote(remote) }
        if remote.version == base.version, local.version > base.version { return .useLocal(local) }

        let localChangedTitle = local.title != base.title
        let remoteChangedTitle = remote.title != base.title
        let localChangedStatus = local.status != base.status
        let remoteChangedStatus = remote.status != base.status
        let localChangedNotes = local.notes != base.notes
        let remoteChangedNotes = remote.notes != base.notes

        if (localChangedTitle && remoteChangedTitle && local.title != remote.title) ||
           (localChangedStatus && remoteChangedStatus && local.status != remote.status) ||
           (localChangedNotes && remoteChangedNotes && local.notes != remote.notes) {
            return .requiresUserChoice(local: local, remote: remote)
        }

        var merged = remote.updatedAt >= local.updatedAt ? remote : local
        if localChangedTitle { merged.title = local.title }
        if localChangedStatus { merged.status = local.status }
        if localChangedNotes { merged.notes = local.notes }
        merged.version = max(local.version, remote.version) + 1
        merged.updatedAt = max(local.updatedAt, remote.updatedAt)
        return .merged(merged)
    }
}
