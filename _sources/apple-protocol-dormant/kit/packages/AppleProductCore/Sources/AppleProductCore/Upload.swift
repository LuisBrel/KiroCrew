import Foundation

public struct UploadChunk: Sendable {
    public let uploadID: UUID
    public let offset: Int
    public let totalBytes: Int
    public let bytes: Data
}

public protocol UploadTransport: Sendable {
    func begin(fileName: String, mediaType: String, byteCount: Int, idempotencyKey: String) async throws -> UUID
    func send(_ chunk: UploadChunk) async throws
    func finish(uploadID: UUID) async throws -> URL
    func cancel(uploadID: UUID) async
}

public enum UploadEvent: Equatable, Sendable {
    case started(UUID)
    case progress(sent: Int, total: Int)
    case completed(URL)
}

public actor UploadCoordinator {
    private let transport: any UploadTransport
    private let maximumBytes: Int
    private let chunkBytes: Int

    public init(transport: any UploadTransport, maximumBytes: Int = 20_000_000, chunkBytes: Int = 256_000) {
        self.transport = transport
        self.maximumBytes = maximumBytes
        self.chunkBytes = chunkBytes
    }

    public func upload(data: Data, fileName: String, mediaType: String, idempotencyKey: String) async throws -> [UploadEvent] {
        guard !data.isEmpty, data.count <= maximumBytes else { throw ProductError.uploadRejected(reason: "size") }
        guard fileName.count <= 255, !fileName.contains("/"), !fileName.contains("\\") else { throw ProductError.uploadRejected(reason: "fileName") }
        guard mediaType.hasPrefix("image/") || mediaType == "application/pdf" else { throw ProductError.uploadRejected(reason: "mediaType") }
        let uploadID = try await transport.begin(fileName: fileName, mediaType: mediaType, byteCount: data.count, idempotencyKey: idempotencyKey)
        var events: [UploadEvent] = [.started(uploadID)]
        do {
            var offset = 0
            while offset < data.count {
                try Task.checkCancellation()
                let end = min(data.count, offset + chunkBytes)
                try await transport.send(UploadChunk(uploadID: uploadID, offset: offset, totalBytes: data.count, bytes: data.subdata(in: offset..<end)))
                offset = end
                events.append(.progress(sent: offset, total: data.count))
            }
            let url = try await transport.finish(uploadID: uploadID)
            events.append(.completed(url))
            return events
        } catch {
            await transport.cancel(uploadID: uploadID)
            if error is CancellationError { throw ProductError.canceled }
            throw error
        }
    }
}
