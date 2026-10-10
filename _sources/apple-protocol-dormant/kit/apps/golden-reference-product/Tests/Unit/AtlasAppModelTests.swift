import XCTest
@testable import Atlas

@MainActor
final class AtlasAppModelTests: XCTestCase {
    func testLaunchUsesDeterministicFixtures() async {
        let model = AtlasAppModel()
        await model.launch(arguments: ["Atlas"])
        XCTAssertEqual(model.projects.count, 2)
        XCTAssertEqual(model.phase, .loaded)
    }

    func testOfflineStateAndQueuedMutation() async {
        let model = AtlasAppModel()
        await model.launch(arguments: ["Atlas", "-offline"])
        let project = try! XCTUnwrap(model.projects.first)
        await model.addTask(title: "Queued", to: project.id)
        XCTAssertEqual(model.phase, .offline)
        XCTAssertEqual(model.pendingMutationCount, 1)
    }
}
