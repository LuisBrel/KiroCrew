import XCTest

// Real UI tests; execution requires Xcode + a simulator. No fake Pro/reviewer bypass.
final class SmokeTests: XCTestCase {
    @MainActor
    func testLaunchShowsPrototypeWarning() {
        let app = XCUIApplication()
        app.launch()
        XCTAssertTrue(app.descendants(matching: .any)["prototype.warning"].waitForExistence(timeout: 10))
        XCTAssertTrue(app.buttons["job.new"].exists)
    }
    @MainActor
    func testCreateAndOpenJob() {
        let app = XCUIApplication()
        app.launch()
        app.buttons["job.new"].tap()
        let field = app.textFields["job.title"]
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        field.tap()
        field.typeText("UI fixture job")
        app.buttons["job.add"].tap()
        let job = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@ AND label CONTAINS %@", "job.row.", "UI fixture job")).firstMatch
        XCTAssertTrue(job.waitForExistence(timeout: 5))
        job.tap()
        XCTAssertTrue(app.navigationBars["Job details"].waitForExistence(timeout: 5))
    }
    @MainActor
    func testBlankTitleShowsError() {
        let app = XCUIApplication()
        app.launch()
        app.buttons["job.new"].tap()
        app.buttons["job.add"].tap()
        XCTAssertTrue(app.descendants(matching: .any)["job.error"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.textFields["job.title"].exists)
    }
    @MainActor
    func testCancelledDraftDoesNotLeakIntoNextForm() {
        let app = XCUIApplication()
        app.launch()
        app.buttons["job.new"].tap()
        let field = app.textFields["job.title"]
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        field.tap()
        field.typeText("Discard me")
        app.buttons["job.cancel"].tap()
        app.buttons["job.new"].tap()
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertNotEqual(field.value as? String, "Discard me")
    }
}
