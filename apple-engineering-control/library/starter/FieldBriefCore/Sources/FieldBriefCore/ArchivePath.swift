import Foundation

public enum ArchivePath {
    /// Lexical allowlist ONLY. A real extractor must additionally reject links,
    /// enforce quotas, canonical containment, collisions and checksum validation.
    public static func isSafeRelative(_ path: String) -> Bool {
        guard !path.isEmpty, path.utf8.count <= 512,
              !path.hasPrefix("/"), !path.contains("\\"),
              !path.contains("%"), !path.contains(":") else { return false }
        let allowed = CharacterSet(charactersIn:
            "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._/")
        guard path.unicodeScalars.allSatisfy({ allowed.contains($0) }) else { return false }
        let components = path.split(separator: "/", omittingEmptySubsequences: false)
        guard components.count <= 5 else { return false }
        return components.allSatisfy { !$0.isEmpty && $0 != "." && $0 != ".." }
    }
}
