import XCTest
@testable import AppleProductUI

final class AppleProductUITests: XCTestCase {
    func testSpacingAndRadiusScalesIncrease() {
        XCTAssertEqual(SpacingToken.allCases.map(\.rawValue), SpacingToken.allCases.map(\.rawValue).sorted())
        XCTAssertEqual(RadiusToken.allCases.map(\.rawValue), RadiusToken.allCases.map(\.rawValue).sorted())
    }

    func testReducedMotionHasUnambiguousFiniteDurations() {
        for role in MotionRole.allCases {
            XCTAssertGreaterThanOrEqual(role.resolvedDuration(reduceMotion: true), 0)
            XCTAssertLessThanOrEqual(role.resolvedDuration(reduceMotion: true), role.durationRange.upperBound)
        }
    }

    func testChartSummaryProvidesTextAlternative() {
        let summary = AccessibleChartSummary.text(for: [ChartDatum(label: "Open", value: 3), ChartDatum(label: "Done", value: 7)], unit: "tasks")
        XCTAssertTrue(summary.contains("highest Done"))
        XCTAssertTrue(summary.contains("10"))
    }

    func testAccessibilityPolicyDefaultsPassMinimums() {
        XCTAssertTrue(AccessibilityPolicy().isValid)
        XCTAssertFalse(AccessibilityPolicy(minimumTarget: 20).isValid)
    }

    func testPlatformPoliciesAreNativeRatherThanUniform() {
        XCTAssertNotEqual(PlatformPolicy.defaults(for: .mac), PlatformPolicy.defaults(for: .iPhone))
        XCTAssertTrue(PlatformPolicy.defaults(for: .iPad).supportsHover)
        XCTAssertEqual(PlatformPolicy.defaults(for: .watch).preferredDensity, "glanceable")
    }
}
