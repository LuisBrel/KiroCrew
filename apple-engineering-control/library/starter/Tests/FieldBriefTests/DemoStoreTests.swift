import XCTest
import FieldBriefCore
@testable import FieldBrief

// Native app-adapter tests. Swift package tests are also included in this target.
final class DemoStoreTests: XCTestCase {
    @MainActor
    func testDemoIsExplicitAndContainsOnlySyntheticContent() {
        let store = DemoStore()
        XCTAssertEqual(store.jobs.count, 1)
        XCTAssertTrue(store.jobs[0].siteLabel.contains("Synthetic"))
    }
    @MainActor
    func testValidTitleIsTrimmed() throws {
        let store = DemoStore()
        try store.add(title: "  Repair door  ")
        XCTAssertEqual(store.jobs.count, 2)
        XCTAssertEqual(store.jobs.last?.title, "Repair door")
    }
    @MainActor
    func testInvalidInputDoesNotMutateJobs() {
        let store = DemoStore()
        let initial = store.jobs
        XCTAssertThrowsError(try store.add(title: "  "))
        XCTAssertThrowsError(try store.add(title: String(repeating: "a", count: 201)))
        XCTAssertEqual(store.jobs, initial)
    }
    @MainActor
    func testFreshStoreDoesNotClaimPersistence() throws {
        let store = DemoStore()
        try store.add(title: "Synthetic transient job")
        XCTAssertEqual(DemoStore().jobs.count, 1)
    }
}
