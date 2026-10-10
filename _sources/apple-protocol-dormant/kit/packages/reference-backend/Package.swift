// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "ReferenceBackend",
    platforms: [.macOS(.v15)],
    products: [
        .library(name: "ReferenceBackendCore", targets: ["ReferenceBackendCore"]),
        .executable(name: "reference-backend", targets: ["ReferenceBackend"])
    ],
    targets: [
        .target(name: "ReferenceBackendCore"),
        .executableTarget(name: "ReferenceBackend", dependencies: ["ReferenceBackendCore"]),
        .testTarget(name: "ReferenceBackendCoreTests", dependencies: ["ReferenceBackendCore"])
    ],
    swiftLanguageModes: [.v6]
)
