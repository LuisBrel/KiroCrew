import XCTest
final class AtlasCriticalFlowUITests: XCTestCase {
    func testOfflineProjectAndTaskFlow() {
        let app = XCUIApplication()
        app.launchArguments = ["-reset-fixtures", "-offline"]
        app.launch()
        XCTAssertTrue(app.descendants(matching: .any)["offline.banner"].firstMatch.waitForExistence(timeout: 10), app.debugDescription)
        app.textFields["task.title.field"].tap()
        app.textFields["task.title.field"].typeText("UI test task")
        app.buttons["task.add.button"].tap()
        XCTAssertEqual(app.staticTexts["sync.pending.count"].label, "1 pending")
    }
}
