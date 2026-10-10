import Foundation
import XCTest
@testable import FieldBriefCore

final class CoreTests: XCTestCase {
    func testValidJob() throws { try Job(title: "Door repair").validate() }
    func testBlankTitleRejected() {
        XCTAssertThrowsError(try Job(title: "  \n").validate())
    }
    func testLongTitleRejected() {
        XCTAssertThrowsError(try Job(title: String(repeating: "x", count: 201)).validate())
    }
    func testNegativeRevisionRejected() {
        XCTAssertThrowsError(try Job(title: "Job", revision: -1).validate())
    }
    func testDuplicateObservationRejected() {
        let item = Observation(title: "Door")
        XCTAssertThrowsError(try Job(title: "Job", observations: [item,item]).validate())
    }
    func testDuplicatePhotoRejected() {
        let photo = PhotoAsset(relativePath: "assets/a.jpg")
        let item = Observation(title: "Door", photos: [photo,photo])
        XCTAssertThrowsError(try Job(title: "Job", observations: [item]).validate())
    }
    func testUnsafePhotoRejected() {
        let item = Observation(title: "Door", photos: [.init(relativePath: "../a.jpg")])
        XCTAssertThrowsError(try Job(title: "Job", observations: [item]).validate())
    }
    func testLongNoteRejected() {
        let item = Observation(title: "Door", note: String(repeating:"a", count:50_001))
        XCTAssertThrowsError(try Job(title:"Job", observations:[item]).validate())
    }
    func testUnicodeNoteAccepted() throws {
        let item = Observation(title: "Tuer / puerta", note: "你好 — إصلاح — café 🛠️")
        try Job(title:"Job", observations:[item]).validate()
    }
    func testReorderKeepsIdentity() throws {
        let a = Observation(title:"a"), b = Observation(title:"b")
        var job = Job(title:"Job", observations:[a,b])
        try job.reorderObservations(to:[b.id,a.id])
        XCTAssertEqual(job.observations,[b,a])
    }
    func testBadReorderIsAtomic() {
        let a = Observation(title:"a"), b = Observation(title:"b")
        var job = Job(title:"Job", observations:[a,b])
        XCTAssertThrowsError(try job.reorderObservations(to:[a.id,a.id]))
        XCTAssertEqual(job.observations,[a,b])
    }
    func testCodableRoundTrip() throws {
        let job = Job(title:"Job", observations:[.init(title:"Door", note:"Checked")])
        let data = try JSONEncoder().encode(job)
        let decoded = try JSONDecoder().decode(Job.self,from:data)
        try decoded.validate()
        XCTAssertEqual(decoded,job)
    }
    func testDecodedInvalidDraftStillNeedsValidation() throws {
        let data = try JSONEncoder().encode(Job(title:""))
        let decoded = try JSONDecoder().decode(Job.self,from:data)
        XCTAssertThrowsError(try decoded.validate())
    }
    func testSafeArchiveNames() {
        for name in ["manifest.json","jobs.json","assets/abc-123.jpg"] {
            XCTAssertTrue(ArchivePath.isSafeRelative(name),name)
        }
    }
    func testUnsafeArchiveNames() {
        for name in ["","/a","../a","assets/../a","assets//a","./a","C:/a",
                     "a\\b","assets/%2e%2e/a","a/./b","a\u{0}b","a/b/c/d/e/f"] {
            XCTAssertFalse(ArchivePath.isSafeRelative(name),name)
        }
    }
    func testExcessiveArchiveNameRejected() {
        XCTAssertFalse(ArchivePath.isSafeRelative(String(repeating:"x",count:513)))
    }
    func testFreeTierBoundary() {
        XCTAssertTrue(FeaturePolicy.allows(.createActiveJob,status:.free,activeJobCount:2))
        XCTAssertFalse(FeaturePolicy.allows(.createActiveJob,status:.free,activeJobCount:3))
    }
    func testProCreatesMoreJobs() {
        XCTAssertTrue(FeaturePolicy.allows(.createActiveJob,status:.verifiedPro,activeJobCount:100))
    }
    func testUnavailableDoesNotTrapData() {
        for status: EntitlementStatus in [.free,.unavailable,.verifiedPro] {
            for feature: Feature in [.readExisting,.exportExisting,.backup,.deleteData] {
                XCTAssertTrue(FeaturePolicy.allows(feature,status:status,activeJobCount:100))
            }
        }
    }
    func testCustomizationRequiresVerifiedPro() {
        XCTAssertFalse(FeaturePolicy.allows(.customizeReport,status:.unavailable))
        XCTAssertTrue(FeaturePolicy.allows(.customizeReport,status:.verifiedPro))
    }
    func testNegativeCountFailsClosed() {
        XCTAssertFalse(FeaturePolicy.allows(.createActiveJob,status:.verifiedPro,activeJobCount:-1))
    }
    func testSnapshotNumbersAndOrder() throws {
        let a = Observation(title:"a"), b = Observation(title:"b")
        let snapshot = try ReportSnapshot.make(from:Job(title:"Job",observations:[b,a]),availableAssets:[])
        XCTAssertEqual(snapshot.items.map(\.number),[1,2])
        XCTAssertEqual(snapshot.items.map { $0.observation.id },[b.id,a.id])
    }
    func testSnapshotMissingAssetRejected() {
        let p = PhotoAsset(relativePath:"assets/a.jpg")
        let job = Job(title:"Job",observations:[.init(title:"a",photos:[p])])
        XCTAssertThrowsError(try ReportSnapshot.make(from:job,availableAssets:[])) { error in
            XCTAssertEqual(error as? DomainError,.missingAsset(p.id))
        }
    }
    func testSnapshotIsIndependentOfLaterEdit() throws {
        var job = Job(title:"Before", observations:[.init(title:"Item")])
        let snapshot = try ReportSnapshot.make(from:job,availableAssets:[])
        job.title = "After"
        XCTAssertEqual(snapshot.title,"Before")
    }
    func testEmptyReportRejected() {
        XCTAssertThrowsError(try ReportSnapshot.make(from: Job(title:"Empty"), availableAssets: [])) {
            XCTAssertEqual($0 as? DomainError, .emptyReport)
        }
    }
    func testEmptyPagination() throws {
        XCTAssertEqual(try PagePacker.pages(for:[],contentHeight:100).count,0)
    }
    func testExactFitPagination() throws {
        let pages = try PagePacker.pages(for:[.init(id:"a",height:50),.init(id:"b",height:42)],contentHeight:100)
        XCTAssertEqual(pages.count,1)
    }
    func testPaginationMakesNewPageWithoutEmptyPages() throws {
        let pages = try PagePacker.pages(for:[.init(id:"a",height:100),.init(id:"b",height:1)],contentHeight:100)
        XCTAssertEqual(pages.map(\.count),[1,1])
    }
    func testOversizedBlockRejectedInsteadOfClipped() {
        XCTAssertThrowsError(try PagePacker.pages(for:[.init(id:"a",height:101)],contentHeight:100))
    }
    func testInvalidGeometryRejected() {
        XCTAssertThrowsError(try PagePacker.pages(for:[],contentHeight:.infinity))
        XCTAssertThrowsError(try PagePacker.pages(for:[],contentHeight:0))
        XCTAssertThrowsError(try PagePacker.pages(for:[],contentHeight:100,gap:-1))
    }
    func testInvalidBlocksRejected() {
        XCTAssertThrowsError(try PagePacker.pages(for:[.init(id:"a",height:.nan)],contentHeight:100))
        XCTAssertThrowsError(try PagePacker.pages(for:[.init(id:"a",height:0)],contentHeight:100))
        XCTAssertThrowsError(try PagePacker.pages(for:[.init(id:"a",height:1),.init(id:"a",height:1)],contentHeight:100))
    }
}

@MainActor
final class RepositoryTests: XCTestCase {
    func testCreateReadAndUpdate() async throws {
        let repo = InMemoryJobRepository()
        var saved = try await repo.save(Job(title:"A"),expectedRevision:nil)
        XCTAssertEqual(saved.revision,1)
        saved.title = "B"
        let updated = try await repo.save(saved,expectedRevision:1)
        XCTAssertEqual(updated.revision,2)
        let read = try await repo.job(id:saved.id)
        XCTAssertEqual(read.title,"B")
    }
    func testStaleWriteRejectedAndCurrentDataPreserved() async throws {
        let repo = InMemoryJobRepository()
        var saved = try await repo.save(Job(title:"A"),expectedRevision:nil)
        saved.title = "B"
        _ = try await repo.save(saved,expectedRevision:1)
        do {
            _ = try await repo.save(saved,expectedRevision:1)
            XCTFail("Expected revision conflict")
        } catch let error as DomainError {
            XCTAssertEqual(error,.revisionConflict(expected:1,actual:2))
        }
        let read = try await repo.job(id:saved.id)
        XCTAssertEqual(read.title,"B")
    }
    func testArchiveFilterAndDataRetained() async throws {
        let repo = InMemoryJobRepository()
        _ = try await repo.save(Job(title:"A",isArchived:true),expectedRevision:nil)
        let active = try await repo.jobs(includeArchived:false)
        let all = try await repo.jobs(includeArchived:true)
        XCTAssertEqual(active.count,0); XCTAssertEqual(all.count,1)
    }
    func testDeleteRequiresCurrentRevision() async throws {
        let repo = InMemoryJobRepository()
        let job = try await repo.save(Job(title:"A"),expectedRevision:nil)
        do { try await repo.delete(id:job.id,expectedRevision:0); XCTFail("Expected conflict") }
        catch { /* expected */ }
        try await repo.delete(id:job.id,expectedRevision:1)
        let all = try await repo.jobs(includeArchived:true)
        XCTAssertTrue(all.isEmpty)
    }
    func testInvalidSaveDoesNotInsert() async throws {
        let repo = InMemoryJobRepository()
        do { _ = try await repo.save(Job(title:""),expectedRevision:nil); XCTFail("Expected validation") }
        catch { /* expected */ }
        let all = try await repo.jobs(includeArchived:true)
        XCTAssertTrue(all.isEmpty)
    }
    func testUpdateOfMissingIDRejected() async throws {
        let repo = InMemoryJobRepository()
        do { _ = try await repo.save(Job(title:"A"),expectedRevision:1); XCTFail("Expected missing") }
        catch let error as DomainError { XCTAssertEqual(error,.jobNotFound) }
    }
}
