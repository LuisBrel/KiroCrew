import Foundation
import ReferenceBackendCore
#if os(Linux)
import Glibc
#else
import Darwin
#endif

@main
struct ReferenceBackendMain {
    static func main() async {
        let port = UInt16(ProcessInfo.processInfo.environment["PORT"] ?? "8080") ?? 8080
        let router = BackendRouter()
        do {
            try await HTTPServer.run(router: router, host: "127.0.0.1", port: port)
        } catch {
            FileHandle.standardError.write(Data("reference-backend failed: \(error)\n".utf8))
            exit(1)
        }
    }
}
