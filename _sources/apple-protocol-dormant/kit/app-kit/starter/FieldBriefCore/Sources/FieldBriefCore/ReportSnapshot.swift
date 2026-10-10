import Foundation

public struct ReportItem: Equatable, Sendable {
    public let number: Int
    public let observation: Observation
}
public struct ReportSnapshot: Equatable, Sendable {
    public let jobID: UUID
    public let revision: Int
    public let title: String
    public let clientLabel: String
    public let siteLabel: String
    public let jobDate: Date
    public let items: [ReportItem]

    public static func make(from job: Job, availableAssets: Set<UUID>) throws -> Self {
        try job.validate()
        guard !job.observations.isEmpty else { throw DomainError.emptyReport }
        for photo in job.observations.flatMap(\.photos) {
            guard availableAssets.contains(photo.id) else { throw DomainError.missingAsset(photo.id) }
        }
        return Self(jobID: job.id, revision: job.revision, title: job.title,
                    clientLabel: job.clientLabel, siteLabel: job.siteLabel, jobDate: job.jobDate,
                    items: job.observations.enumerated().map {
                        ReportItem(number: $0.offset + 1, observation: $0.element)
                    })
    }
}
public struct ReportBlock: Equatable, Sendable {
    public let id: String
    public let height: Double
    public init(id: String, height: Double) { self.id = id; self.height = height }
}
public enum PaginationError: Error, Equatable, Sendable {
    case invalidGeometry, invalidBlock, duplicateBlockID, oversizedBlock(String)
}
public enum PagePacker {
    /// Packs PRE-MEASURED, splittable-content-already-split blocks. Does not measure text.
    public static func pages(for blocks: [ReportBlock], contentHeight: Double,
                             gap: Double = 8) throws -> [[ReportBlock]] {
        guard contentHeight.isFinite, contentHeight > 0, gap.isFinite, gap >= 0 else {
            throw PaginationError.invalidGeometry
        }
        var pages: [[ReportBlock]] = []
        var current: [ReportBlock] = []
        var used = 0.0
        var ids = Set<String>()
        for block in blocks {
            guard !block.id.isEmpty, block.height.isFinite, block.height > 0 else {
                throw PaginationError.invalidBlock
            }
            guard ids.insert(block.id).inserted else { throw PaginationError.duplicateBlockID }
            guard block.height <= contentHeight else { throw PaginationError.oversizedBlock(block.id) }
            let extra = current.isEmpty ? block.height : gap + block.height
            if used + extra > contentHeight {
                pages.append(current); current = [block]; used = block.height
            } else {
                current.append(block); used += extra
            }
        }
        if !current.isEmpty { pages.append(current) }
        return pages
    }
}
