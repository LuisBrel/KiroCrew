// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "AppleProductCore",
    platforms: [.iOS(.v18), .macOS(.v15), .watchOS(.v11), .tvOS(.v18), .visionOS(.v2)],
    products: [.library(name: "AppleProductCore", targets: ["AppleProductCore"])],
    targets: [
        .target(name: "AppleProductCore"),
        .testTarget(name: "AppleProductCoreTests", dependencies: ["AppleProductCore"])
    ],
    swiftLanguageModes: [.v6]
)
