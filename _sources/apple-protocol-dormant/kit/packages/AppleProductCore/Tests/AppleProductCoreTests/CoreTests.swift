import Foundation
import XCTest
@testable import AppleProductCore

final class CoreTests: XCTestCase {
    func testStoredTaskRoundTripKeepsDomainBoundary() throws {
        let task = TaskItem(projectID: UUID(), title: "Write report", dueAt: Date(timeIntervalSince1970: 123), updatedAt: Date(timeIntervalSince1970: 100), version: 4)
        XCTAssertEqual(try StoredTask(task: task).domain(), task)
    }

    func testSearchIsCaseAndDiacriticInsensitive() {
        let projectID = UUID()
        let tasks = [TaskItem(projectID: projectID, title: "Résumé review"), TaskItem(projectID: projectID, title: "Ship build")]
        XCTAssertEqual(TaskSearch.filter(tasks, query: "resume").map(\.title), ["Résumé review"])
    }

    func testConflictResolverMergesIndependentFields() {
        let projectID = UUID()
        let base = TaskItem(projectID: projectID, title: "Base", notes: "", status: .backlog, updatedAt: Date(timeIntervalSince1970: 1), version: 1)
        var local = base
        local.title = "Local title"
        local.version = 2
        var remote = base
        remote.status = .completed
        remote.version = 2
        switch TaskConflictResolver.resolve(base: base, local: local, remote: remote) {
        case .merged(let value):
            XCTAssertEqual(value.title, "Local title")
            XCTAssertEqual(value.status, .completed)
        default: XCTFail("Expected a safe field-level merge")
        }
    }

    func testConflictResolverRequiresChoiceForSameField() {
        let projectID = UUID()
        let base = TaskItem(projectID: projectID, title: "Base", version: 1)
        var local = base; local.title = "Local"; local.version = 2
        var remote = base; remote.title = "Remote"; remote.version = 2
        guard case .requiresUserChoice = TaskConflictResolver.resolve(base: base, local: local, remote: remote) else {
            return XCTFail("Expected explicit conflict")
        }
    }

    func testAnalyticsRejectsSensitiveProperties() {
        XCTAssertThrowsError(try AnalyticsEvent(name: "login_complete", properties: ["email": "a@example.com"]))
        XCTAssertNoThrow(try AnalyticsEvent(name: "login_complete", properties: ["source": "settings"]))
    }
}

private actor RecordingExecutor: MutationExecutor {
    var identifiers: [UUID] = []
    func execute(_ mutation: PendingMutation) async throws { identifiers.append(mutation.id) }
}

final class OfflineQueueTests: XCTestCase {
    func testQueueDeduplicatesIdempotencyKeyAndDrains() async {
        let queue = OfflineQueue()
        let first = PendingMutation(kind: .update, resource: "tasks/1", payload: Data(), idempotencyKey: "same")
        let second = PendingMutation(kind: .update, resource: "tasks/1", payload: Data(), idempotencyKey: "same")
        await queue.enqueue(first)
        await queue.enqueue(second)
        let queuedCount = await queue.snapshot().count
        XCTAssertEqual(queuedCount, 1)
        let report = await queue.drain(using: RecordingExecutor())
        XCTAssertEqual(report, DrainReport(succeeded: 1, retryableFailures: 0, terminalFailures: 0, remaining: 0))
    }
}

private actor FakeAuthAPI: AuthenticationAPI {
    let session: AuthSession
    init(session: AuthSession) { self.session = session }
    func register(email: String, password: String, displayName: String) async throws -> AuthSession { session }
    func login(email: String, password: String) async throws -> AuthSession { session }
    func refresh(refreshToken: String) async throws -> AuthSession { session }
    func changePassword(current: String, replacement: String) async throws {}
    func deleteAccount() async throws {}
}

final class AuthenticationTests: XCTestCase {
    func testLoginPersistsTokensAndLogoutClearsState() async throws {
        let user = User(email: "person@example.com", displayName: "Person")
        let tokens = AuthTokens(accessToken: "access", refreshToken: "refresh", expiresAt: Date().addingTimeInterval(3600))
        let tokenStore = MemoryTokenStore()
        let store = AuthenticationStore(api: FakeAuthAPI(session: AuthSession(user: user, tokens: tokens)), tokenStore: tokenStore)
        try await store.login(email: user.email, password: "long-password-value")
        let signedInState = await store.state
        let storedTokens = try await tokenStore.load()
        XCTAssertEqual(signedInState, .signedIn(user))
        XCTAssertEqual(storedTokens, tokens)
        try await store.logout()
        let signedOutState = await store.state
        XCTAssertEqual(signedOutState, .signedOut)
    }
}

private actor FakeUploadTransport: UploadTransport {
    let identifier = UUID()
    var offsets: [Int] = []
    func begin(fileName: String, mediaType: String, byteCount: Int, idempotencyKey: String) async throws -> UUID { identifier }
    func send(_ chunk: UploadChunk) async throws { offsets.append(chunk.offset) }
    func finish(uploadID: UUID) async throws -> URL { URL(string: "https://example.invalid/file")! }
    func cancel(uploadID: UUID) async {}
}

final class UploadTests: XCTestCase {
    func testUploadReportsBoundedProgress() async throws {
        let transport = FakeUploadTransport()
        let coordinator = UploadCoordinator(transport: transport, maximumBytes: 10, chunkBytes: 2)
        let events = try await coordinator.upload(data: Data([1, 2, 3, 4, 5]), fileName: "photo.jpg", mediaType: "image/jpeg", idempotencyKey: "upload-1")
        XCTAssertEqual(events.count, 5)
        XCTAssertEqual(events.last, .completed(URL(string: "https://example.invalid/file")!))
    }
}
