// swift-tools-version: 6.0
import PackageDescription
let package = Package(
    name: "FieldBriefCore",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [.library(name: "FieldBriefCore", targets: ["FieldBriefCore"])],
    targets: [
        .target(name: "FieldBriefCore"),
        .testTarget(name: "FieldBriefCoreTests", dependencies: ["FieldBriefCore"])
    ]
)
