import Foundation

public protocol JobRepository: Sendable {
    func jobs(includeArchived: Bool) async throws -> [Job]
    func job(id: UUID) async throws -> Job
    /// nil expectedRevision means create-only; existing writes use the last read revision.
    func save(_ job: Job, expectedRevision: Int?) async throws -> Job
    func delete(id: UUID, expectedRevision: Int) async throws
}

/// Test/demo adapter only. NEVER use this as fallback on a production store error.
public actor InMemoryJobRepository: JobRepository {
    private var storage: [UUID: Job] = [:]
    public init() {}
    public func jobs(includeArchived: Bool = false) async throws -> [Job] {
        storage.values.filter { includeArchived || !$0.isArchived }.sorted {
            if $0.updatedAt == $1.updatedAt { return $0.id.uuidString < $1.id.uuidString }
            return $0.updatedAt > $1.updatedAt
        }
    }
    public func job(id: UUID) async throws -> Job {
        guard let job = storage[id] else { throw DomainError.jobNotFound }
        return job
    }
    public func save(_ job: Job, expectedRevision: Int?) async throws -> Job {
        try job.validate()
        var saved = job
        if let current = storage[job.id] {
            guard expectedRevision == current.revision else {
                throw DomainError.revisionConflict(expected: expectedRevision, actual: current.revision)
            }
            guard current.revision < Int.max else { throw DomainError.invalidRevision }
            saved.revision = current.revision + 1
        } else {
            guard expectedRevision == nil else { throw DomainError.jobNotFound }
            saved.revision = 1
        }
        saved.updatedAt = Date()
        storage[job.id] = saved
        return saved
    }
    public func delete(id: UUID, expectedRevision: Int) async throws {
        guard let current = storage[id] else { throw DomainError.jobNotFound }
        guard current.revision == expectedRevision else {
            throw DomainError.revisionConflict(expected: expectedRevision, actual: current.revision)
        }
        storage.removeValue(forKey: id)
    }
}
