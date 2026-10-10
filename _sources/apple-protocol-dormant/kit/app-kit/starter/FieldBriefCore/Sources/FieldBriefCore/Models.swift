import Foundation

public enum PhotoPhase: String, Codable, CaseIterable, Sendable {
    case before, work, after
}
public enum ObservationState: String, Codable, Sendable {
    case open, completed, notApplicable
}
public struct PhotoAsset: Identifiable, Codable, Equatable, Sendable {
    public let id: UUID
    public var relativePath: String
    public var phase: PhotoPhase
    public var caption: String
    public init(id: UUID = UUID(), relativePath: String,
                phase: PhotoPhase = .work, caption: String = "") {
        self.id = id; self.relativePath = relativePath
        self.phase = phase; self.caption = caption
    }
}
public struct Observation: Identifiable, Codable, Equatable, Sendable {
    public let id: UUID
    public var title: String
    public var note: String
    public var state: ObservationState
    public var photos: [PhotoAsset]
    public init(id: UUID = UUID(), title: String, note: String = "",
                state: ObservationState = .open, photos: [PhotoAsset] = []) {
        self.id = id; self.title = title; self.note = note
        self.state = state; self.photos = photos
    }
}
public struct Job: Identifiable, Codable, Equatable, Sendable {
    public let id: UUID
    public var title: String
    public var clientLabel: String
    public var siteLabel: String
    /// A user-entered business date, not a verified capture timestamp.
    public var jobDate: Date
    public var updatedAt: Date
    public var revision: Int
    public var isArchived: Bool
    public var observations: [Observation]
    public init(id: UUID = UUID(), title: String, clientLabel: String = "",
                siteLabel: String = "", jobDate: Date = Date(),
                updatedAt: Date = Date(), revision: Int = 0,
                isArchived: Bool = false, observations: [Observation] = []) {
        self.id = id; self.title = title; self.clientLabel = clientLabel
        self.siteLabel = siteLabel; self.jobDate = jobDate
        self.updatedAt = updatedAt; self.revision = revision
        self.isArchived = isArchived; self.observations = observations
    }
}
public enum DomainError: Error, Equatable, Sendable {
    case blankTitle
    case textTooLong(field: String)
    case invalidRevision
    case tooManyItems
    case duplicateObservationID
    case duplicatePhotoID
    case unsafeAssetPath
    case invalidOrder
    case missingAsset(UUID)
    case emptyReport
    case jobNotFound
    case revisionConflict(expected: Int?, actual: Int)
}

extension Job {
    /// Drafts may be incomplete; call at persistence, decode/import and report boundaries.
    public func validate() throws {
        guard !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw DomainError.blankTitle
        }
        guard title.count <= 200 else { throw DomainError.textTooLong(field: "title") }
        guard clientLabel.count <= 2_000, siteLabel.count <= 2_000 else {
            throw DomainError.textTooLong(field: "client/site")
        }
        guard revision >= 0 else { throw DomainError.invalidRevision }
        guard observations.count <= 1_000 else { throw DomainError.tooManyItems }
        var observationIDs = Set<UUID>()
        var photoIDs = Set<UUID>()
        for observation in observations {
            guard observationIDs.insert(observation.id).inserted else {
                throw DomainError.duplicateObservationID
            }
            guard !observation.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                throw DomainError.blankTitle
            }
            guard observation.title.count <= 200, observation.note.count <= 50_000 else {
                throw DomainError.textTooLong(field: "observation")
            }
            guard observation.photos.count <= 200 else { throw DomainError.tooManyItems }
            for photo in observation.photos {
                guard photoIDs.insert(photo.id).inserted else { throw DomainError.duplicatePhotoID }
                guard photo.caption.count <= 4_000 else {
                    throw DomainError.textTooLong(field: "caption")
                }
                guard ArchivePath.isSafeRelative(photo.relativePath) else {
                    throw DomainError.unsafeAssetPath
                }
            }
        }
        guard photoIDs.count <= 2_000 else { throw DomainError.tooManyItems }
    }
    /// Reorder without renaming IDs or trusting displayed item numbers.
    public mutating func reorderObservations(to ids: [UUID]) throws {
        guard ids.count == observations.count, Set(ids).count == ids.count,
              Set(ids) == Set(observations.map(\.id)) else { throw DomainError.invalidOrder }
        let lookup = Dictionary(uniqueKeysWithValues: observations.map { ($0.id, $0) })
        observations = ids.compactMap { lookup[$0] }
    }
}
