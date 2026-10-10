import XCTest

final class DesignQualityTests: XCTestCase {
    @MainActor
    func testDebugGalleryIsClearlyIdentified() {
        let app = XCUIApplication()
        app.launchArguments = ["--design-gallery"]
        app.launch()
        XCTAssertTrue(app.navigationBars["Design gallery"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.otherElements["gallery.warning"].exists ||
                      app.staticTexts["Design reference only"].exists)
        let capture = XCTAttachment(screenshot: app.screenshot())
        capture.name = "Synthetic gallery — not production UI approval"
        capture.lifetime = .keepAlways
        add(capture)
    }

    @MainActor
    func testNativeGalleryAccessibilityAudit() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--design-gallery"]
        app.launch()
        XCTAssertTrue(app.navigationBars["Design gallery"].waitForExistence(timeout: 5))
        // iOS 17+ API. Keep findings visible; do not add broad audit exemptions.
        try app.performAccessibilityAudit()
    }

    @MainActor
    func testDarkGalleryAccessibilityAndCapture() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--design-gallery", "--gallery-dark"]
        app.launch()
        XCTAssertTrue(app.navigationBars["Design gallery"].waitForExistence(timeout: 5))
        try app.performAccessibilityAudit()
        let image = XCTAttachment(screenshot: app.screenshot())
        image.name = "Dark reference gallery — actual simulator render"
        image.lifetime = .keepAlways
        add(image)
    }

    @MainActor
    func testLargestTextGalleryKeepsControlsReachable() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--design-gallery", "-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL"]
        app.launch()
        XCTAssertTrue(app.navigationBars["Design gallery"].waitForExistence(timeout: 5))
        XCTAssertEqual(app.staticTexts["gallery.text.size"].label, "Accessibility XXXL", "Verify that this scenario really uses the largest text category")
        let button = app.buttons["gallery.inspect"]
        for _ in 0..<8 {
            if button.isHittable { break }
            app.swipeUp()
        }
        XCTAssertTrue(button.isHittable, "Large text must not make the inspection action unreachable")
        button.tap()
        XCTAssertEqual(app.staticTexts["gallery.action.result"].label, "Reference action activated")
        // This case verifies fixed-largest-size reachability. The default and
        // dark cases independently run the complete Dynamic Type audit.
        let image = XCTAttachment(screenshot: app.screenshot())
        image.name = "Largest text — reachable reference controls"
        image.lifetime = .keepAlways
        add(image)
    }

}
