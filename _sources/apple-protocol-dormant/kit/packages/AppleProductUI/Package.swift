// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "AppleProductUI",
    platforms: [.iOS(.v18), .macOS(.v15), .watchOS(.v11), .tvOS(.v18), .visionOS(.v2)],
    products: [.library(name: "AppleProductUI", targets: ["AppleProductUI"])],
    targets: [
        .target(name: "AppleProductUI", path: "Sources"),
        .testTarget(name: "AppleProductUITests", dependencies: ["AppleProductUI"], path: "Tests")
    ],
    swiftLanguageModes: [.v6]
)
