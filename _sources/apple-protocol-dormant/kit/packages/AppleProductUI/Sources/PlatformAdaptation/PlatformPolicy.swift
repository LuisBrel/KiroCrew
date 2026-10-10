import Foundation

public enum ProductPlatform: String, CaseIterable, Sendable { case iPhone, iPad, mac, watch, television, spatial }

public struct PlatformPolicy: Equatable, Sendable {
    public let platform: ProductPlatform
    public let usesSidebar: Bool
    public let supportsHover: Bool
    public let preferredDensity: String

    public static func defaults(for platform: ProductPlatform) -> PlatformPolicy {
        switch platform {
        case .iPhone: PlatformPolicy(platform: platform, usesSidebar: false, supportsHover: false, preferredDensity: "comfortable")
        case .iPad: PlatformPolicy(platform: platform, usesSidebar: true, supportsHover: true, preferredDensity: "comfortable")
        case .mac: PlatformPolicy(platform: platform, usesSidebar: true, supportsHover: true, preferredDensity: "compact")
        case .watch: PlatformPolicy(platform: platform, usesSidebar: false, supportsHover: false, preferredDensity: "glanceable")
        case .television: PlatformPolicy(platform: platform, usesSidebar: false, supportsHover: false, preferredDensity: "focus-spacious")
        case .spatial: PlatformPolicy(platform: platform, usesSidebar: false, supportsHover: true, preferredDensity: "spatial-comfort")
        }
    }
}
