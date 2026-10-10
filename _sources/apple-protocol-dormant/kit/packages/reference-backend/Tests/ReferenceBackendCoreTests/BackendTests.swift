import Foundation
import XCTest
@testable import ReferenceBackendCore

final class CryptoTests: XCTestCase {
    func testSHA256KnownVector() {
        XCTAssertEqual(SHA256.hex(Data("abc".utf8)), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    }

    func testPasswordHasherVerifiesWithoutStoringPassword() {
        let hasher = PBKDF2PasswordHasher(iterations: 1_000)
        let hash = hasher.hash("correct-horse-battery", salt: Data("fixed-salt".utf8))
        XCTAssertTrue(hasher.verify("correct-horse-battery", against: hash))
        XCTAssertFalse(hasher.verify("incorrect-password", against: hash))
        XCTAssertFalse(hash.digest.contains("correct-horse"))
    }
}

final class StoreTests: XCTestCase {
    func testIdempotentProjectCreationReturnsSameProjectAndRejectsPayloadMismatch() async throws {
        let store = AtlasStore(hasher: PBKDF2PasswordHasher(iterations: 1_000))
        let session = try await store.register(email: "person@example.com", password: "long-password-value", displayName: "Person")
        let accountID = try await store.authorize(session.accessToken)
        let body = Data("one".utf8)
        let first = try await store.createProject(ownerID: accountID, name: "Atlas", summary: "", idempotencyKey: "key-1", payload: body)
        let second = try await store.createProject(ownerID: accountID, name: "Atlas", summary: "", idempotencyKey: "key-1", payload: body)
        XCTAssertEqual(first, second)
        do {
            _ = try await store.createProject(ownerID: accountID, name: "Other", summary: "", idempotencyKey: "key-1", payload: Data("two".utf8))
            XCTFail("Expected mismatch")
        } catch { XCTAssertEqual(error as? BackendError, .idempotencyMismatch) }
    }

    func testAuthorizationPreventsCrossAccountTaskAccess() async throws {
        let store = AtlasStore(hasher: PBKDF2PasswordHasher(iterations: 1_000))
        let owner = try await store.register(email: "owner@example.com", password: "long-password-value", displayName: "Owner")
        let other = try await store.register(email: "other@example.com", password: "long-password-value", displayName: "Other")
        let ownerID = try await store.authorize(owner.accessToken)
        let otherID = try await store.authorize(other.accessToken)
        let project = try await store.createProject(ownerID: ownerID, name: "Private", summary: "", idempotencyKey: "p", payload: Data("p".utf8))
        do {
            _ = try await store.listTasks(ownerID: otherID, projectID: project.id, cursor: nil, limit: 10)
            XCTFail("Expected forbidden")
        } catch { XCTAssertEqual(error as? BackendError, .forbidden) }
    }
}

final class RouterTests: XCTestCase {
    func testHealthAndStructuredRequestID() async throws {
        let router = BackendRouter(store: AtlasStore(hasher: PBKDF2PasswordHasher(iterations: 1_000)))
        let response = await router.handle(BackendRequest(method: "GET", target: "/healthz", headers: ["X-Request-ID": "test-1"]))
        XCTAssertEqual(response.status, 200)
        XCTAssertEqual(response.headers["X-Request-ID"], "test-1")
    }

    func testRegisterLoginProjectAndPaginationContract() async throws {
        let router = BackendRouter(store: AtlasStore(hasher: PBKDF2PasswordHasher(iterations: 1_000)))
        let registerBody = try JSONSerialization.data(withJSONObject: ["email": "person@example.com", "password": "long-password-value", "displayName": "Person"])
        let registration = await router.handle(BackendRequest(method: "POST", target: "/v1/auth/register", body: registerBody))
        XCTAssertEqual(registration.status, 201)
        let token = try JSONSerialization.jsonObject(with: registration.body) as! [String: Any]
        let access = token["accessToken"] as! String
        let projectBody = try JSONSerialization.data(withJSONObject: ["name": "Atlas", "summary": "Reference"])
        let created = await router.handle(BackendRequest(method: "POST", target: "/v1/projects", headers: ["Authorization": "Bearer \(access)", "Idempotency-Key": "create-1"], body: projectBody))
        XCTAssertEqual(created.status, 201)
        let listed = await router.handle(BackendRequest(method: "GET", target: "/v1/projects?limit=1", headers: ["Authorization": "Bearer \(access)"]))
        XCTAssertEqual(listed.status, 200)
        XCTAssertTrue(String(data: listed.body, encoding: .utf8)!.contains("Atlas"))
    }

    func testMalformedJSONAndOversizedPayloadAreBounded() async {
        let router = BackendRouter(store: AtlasStore(hasher: PBKDF2PasswordHasher(iterations: 1_000)))
        let malformed = await router.handle(BackendRequest(method: "POST", target: "/v1/auth/register", body: Data("{".utf8)))
        XCTAssertEqual(malformed.status, 400)
        let oversized = await router.handle(BackendRequest(method: "POST", target: "/v1/auth/register", body: Data(repeating: 0, count: 1_000_001)))
        XCTAssertEqual(oversized.status, 413)
    }
}
