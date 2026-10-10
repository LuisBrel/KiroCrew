import Foundation

public enum MutationKind: String, Codable, Sendable { case create, update, delete, upload }

public struct PendingMutation: Identifiable, Codable, Equatable, Sendable {
    public let id: UUID
    public let kind: MutationKind
    public let resource: String
    public let payload: Data
    public let idempotencyKey: String
    public let createdAt: Date
    public var attemptCount: Int

    public init(id: UUID = UUID(), kind: MutationKind, resource: String, payload: Data, idempotencyKey: String, createdAt: Date = .now, attemptCount: Int = 0) {
        self.id = id
        self.kind = kind
        self.resource = resource
        self.payload = payload
        self.idempotencyKey = idempotencyKey
        self.createdAt = createdAt
        self.attemptCount = attemptCount
    }
}

public protocol MutationExecutor: Sendable {
    func execute(_ mutation: PendingMutation) async throws
}

public struct DrainReport: Equatable, Sendable {
    public let succeeded: Int
    public let retryableFailures: Int
    public let terminalFailures: Int
    public let remaining: Int
}

public actor OfflineQueue {
    private var operations: [PendingMutation]
    private var isDraining = false

    public init(operations: [PendingMutation] = []) {
        self.operations = operations.sorted { $0.createdAt < $1.createdAt }
    }

    public func enqueue(_ mutation: PendingMutation) {
        guard !operations.contains(where: { $0.idempotencyKey == mutation.idempotencyKey }) else { return }
        operations.append(mutation)
        operations.sort { $0.createdAt < $1.createdAt }
    }

    public func snapshot() -> [PendingMutation] { operations }

    public func drain(using executor: any MutationExecutor, maximumAttempts: Int = 3) async -> DrainReport {
        guard !isDraining else { return DrainReport(succeeded: 0, retryableFailures: 0, terminalFailures: 0, remaining: operations.count) }
        isDraining = true
        defer { isDraining = false }
        var succeeded = 0
        var retryable = 0
        var terminal = 0
        let identifiers = operations.map(\.id)
        for identifier in identifiers {
            guard let index = operations.firstIndex(where: { $0.id == identifier }) else { continue }
            let current = operations[index]
            do {
                try Task.checkCancellation()
                try await executor.execute(current)
                operations.removeAll { $0.id == identifier }
                succeeded += 1
            } catch is CancellationError {
                return DrainReport(succeeded: succeeded, retryableFailures: retryable, terminalFailures: terminal, remaining: operations.count)
            } catch let error as ProductError {
                switch error {
                case .invalidInput, .forbidden, .notFound, .uploadRejected:
                    operations.removeAll { $0.id == identifier }
                    terminal += 1
                default:
                    if let retryIndex = operations.firstIndex(where: { $0.id == identifier }) {
                        operations[retryIndex].attemptCount += 1
                        if operations[retryIndex].attemptCount >= maximumAttempts {
                            operations.remove(at: retryIndex)
                            terminal += 1
                        } else {
                            retryable += 1
                        }
                    }
                }
            } catch {
                if let retryIndex = operations.firstIndex(where: { $0.id == identifier }) {
                    operations[retryIndex].attemptCount += 1
                    retryable += 1
                }
            }
        }
        return DrainReport(succeeded: succeeded, retryableFailures: retryable, terminalFailures: terminal, remaining: operations.count)
    }
}
