import Foundation
import ReferenceBackendCore
#if os(Linux)
import Glibc
#else
import Darwin
#endif

struct HTTPServer {
    static func run(router: BackendRouter, host: String = "127.0.0.1", port: UInt16 = 8080) async throws {
        #if os(Linux)
        let descriptor = socket(AF_INET, Int32(SOCK_STREAM.rawValue), 0)
        #else
        let descriptor = socket(AF_INET, SOCK_STREAM, 0)
        #endif
        guard descriptor >= 0 else { throw ServerError.socket }
        defer { platformClose(descriptor) }
        var reuse: Int32 = 1
        guard setsockopt(descriptor, SOL_SOCKET, SO_REUSEADDR, &reuse, socklen_t(MemoryLayout.size(ofValue: reuse))) == 0 else { throw ServerError.socketOption }
        var address = sockaddr_in()
        address.sin_family = sa_family_t(AF_INET)
        address.sin_port = port.bigEndian
        guard inet_pton(AF_INET, host, &address.sin_addr) == 1 else { throw ServerError.address }
        let bindResult = withUnsafePointer(to: &address) { pointer in
            pointer.withMemoryRebound(to: sockaddr.self, capacity: 1) { bind(descriptor, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) }
        }
        guard bindResult == 0, listen(descriptor, 128) == 0 else { throw ServerError.bind }
        print("{\"event\":\"server_started\",\"host\":\"\(host)\",\"port\":\(port)}")
        while true {
            var clientAddress = sockaddr()
            var length = socklen_t(MemoryLayout<sockaddr>.size)
            let client = accept(descriptor, &clientAddress, &length)
            if client < 0 { continue }
            do {
                let request = try readRequest(client)
                let response = await router.handle(request)
                try writeResponse(response, client)
            } catch {
                let body = Data("{\"error\":{\"code\":\"bad_request\",\"message\":\"Malformed request.\",\"requestID\":\"unavailable\"}}".utf8)
                try? writeResponse(BackendResponse(status: 400, headers: ["Content-Type": "application/json"], body: body), client)
            }
            platformClose(client)
        }
    }

    private static func readRequest(_ descriptor: Int32) throws -> BackendRequest {
        var data = Data()
        var buffer = [UInt8](repeating: 0, count: 8192)
        var expectedBody = 0
        var headerEnd: Range<Data.Index>?
        repeat {
            let count = recv(descriptor, &buffer, buffer.count, 0)
            guard count > 0 else { throw ServerError.read }
            data.append(contentsOf: buffer.prefix(Int(count)))
            guard data.count <= 1_100_000 else { throw ServerError.tooLarge }
            if headerEnd == nil, let range = data.range(of: Data("\r\n\r\n".utf8)) {
                headerEnd = range
                let headerText = String(data: data[..<range.lowerBound], encoding: .utf8) ?? ""
                expectedBody = headerText.components(separatedBy: "\r\n").first(where: { $0.lowercased().hasPrefix("content-length:") }).flatMap { Int($0.split(separator: ":", maxSplits: 1)[1].trimmingCharacters(in: .whitespaces)) } ?? 0
            }
        } while headerEnd == nil || data.count < (headerEnd?.upperBound ?? 0) + expectedBody
        guard let headerEnd, let headerText = String(data: data[..<headerEnd.lowerBound], encoding: .utf8) else { throw ServerError.read }
        let lines = headerText.components(separatedBy: "\r\n")
        guard let requestLine = lines.first else { throw ServerError.read }
        let parts = requestLine.split(separator: " ")
        guard parts.count == 3 else { throw ServerError.read }
        var headers: [String: String] = [:]
        for line in lines.dropFirst() {
            let fields = line.split(separator: ":", maxSplits: 1)
            if fields.count == 2 { headers[String(fields[0])] = fields[1].trimmingCharacters(in: .whitespaces) }
        }
        return BackendRequest(method: String(parts[0]), target: String(parts[1]), headers: headers, body: Data(data[headerEnd.upperBound..<headerEnd.upperBound + expectedBody]))
    }

    private static func writeResponse(_ response: BackendResponse, _ descriptor: Int32) throws {
        let reason = [200: "OK", 201: "Created", 204: "No Content", 400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 409: "Conflict", 413: "Payload Too Large", 429: "Too Many Requests", 500: "Internal Server Error"][response.status] ?? "Response"
        var headers = response.headers
        headers["Content-Length"] = String(response.body.count)
        headers["Connection"] = "close"
        let head = "HTTP/1.1 \(response.status) \(reason)\r\n" + headers.sorted { $0.key < $1.key }.map { "\($0.key): \($0.value)\r\n" }.joined() + "\r\n"
        var data = Data(head.utf8); data.append(response.body)
        try data.withUnsafeBytes { bytes in
            var offset = 0
            while offset < bytes.count {
                let count = send(descriptor, bytes.baseAddress!.advanced(by: offset), bytes.count - offset, 0)
                guard count > 0 else { throw ServerError.write }
                offset += count
            }
        }
    }
}

enum ServerError: Error { case socket, socketOption, address, bind, read, write, tooLarge }
private func platformClose(_ descriptor: Int32) {
    #if os(Linux)
    _ = Glibc.close(descriptor)
    #else
    _ = Darwin.close(descriptor)
    #endif
}
