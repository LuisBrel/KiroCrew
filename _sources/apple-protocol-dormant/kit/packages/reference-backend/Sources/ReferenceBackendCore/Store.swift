import Foundation

private struct AccessSession: Sendable {
    let accountID: UUID
    let refreshToken: String
    let expiresAt: Date
}

private struct IdempotencyRecord: Sendable {
    let payloadHash: String
    let projectID: UUID
    let expiresAt: Date
}

public actor AtlasStore {
    private var accounts: [UUID: Account] = [:]
    private var accountByEmail: [String: UUID] = [:]
    private var sessions: [String: AccessSession] = [:]
    private var refreshToAccess: [String: String] = [:]
    private var projects: [UUID: ProjectRecord] = [:]
    private var tasks: [UUID: TaskRecord] = [:]
    private var idempotency: [String: IdempotencyRecord] = [:]
    private let hasher: PBKDF2PasswordHasher

    public init(hasher: PBKDF2PasswordHasher = PBKDF2PasswordHasher()) { self.hasher = hasher }

    public func register(email rawEmail: String, password: String, displayName: String, now: Date = .now) throws -> SessionTokens {
        let email = rawEmail.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        guard email.contains("@"), email.count <= 254 else { throw BackendError.invalidInput("email") }
        guard password.count >= 12, password.count <= 256 else { throw BackendError.invalidInput("password") }
        guard !displayName.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, displayName.count <= 100 else { throw BackendError.invalidInput("displayName") }
        guard accountByEmail[email] == nil else { throw BackendError.conflict("account_exists") }
        let account = Account(id: UUID(), email: email, displayName: displayName, passwordHash: hasher.hash(password), createdAt: now)
        accounts[account.id] = account
        accountByEmail[email] = account.id
        return createSession(account: account, now: now)
    }

    public func login(email rawEmail: String, password: String, now: Date = .now) throws -> SessionTokens {
        let email = rawEmail.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        guard let id = accountByEmail[email], let account = accounts[id], hasher.verify(password, against: account.passwordHash) else {
            throw BackendError.unauthenticated
        }
        return createSession(account: account, now: now)
    }

    public func refresh(_ refreshToken: String, now: Date = .now) throws -> SessionTokens {
        guard let access = refreshToAccess.removeValue(forKey: refreshToken),
              let session = sessions.removeValue(forKey: access), session.expiresAt.addingTimeInterval(30 * 24 * 3600) > now,
              let account = accounts[session.accountID] else { throw BackendError.unauthenticated }
        return createSession(account: account, now: now)
    }

    public func authorize(_ accessToken: String, now: Date = .now) throws -> UUID {
        guard let session = sessions[accessToken], session.expiresAt > now else { throw BackendError.unauthenticated }
        return session.accountID
    }

    public func deleteAccount(accountID: UUID) throws {
        guard accounts.removeValue(forKey: accountID) != nil else { throw BackendError.notFound }
        accountByEmail = accountByEmail.filter { $0.value != accountID }
        sessions = sessions.filter { $0.value.accountID != accountID }
        projects = projects.filter { $0.value.ownerID != accountID }
        let remainingProjects = Set(projects.keys)
        tasks = tasks.filter { remainingProjects.contains($0.value.projectID) }
    }

    public func createProject(ownerID: UUID, name: String, summary: String, idempotencyKey: String, payload: Data, now: Date = .now) throws -> ProjectRecord {
        let normalized = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !normalized.isEmpty, normalized.count <= 120, summary.count <= 1000 else { throw BackendError.invalidInput("project") }
        guard !idempotencyKey.isEmpty, idempotencyKey.count <= 128 else { throw BackendError.invalidInput("idempotencyKey") }
        let scope = "\(ownerID.uuidString):create-project:\(idempotencyKey)"
        let payloadHash = SHA256.hex(payload)
        idempotency = idempotency.filter { $0.value.expiresAt > now }
        if let prior = idempotency[scope] {
            guard prior.payloadHash == payloadHash else { throw BackendError.idempotencyMismatch }
            guard let project = projects[prior.projectID] else { throw BackendError.conflict("idempotency_record_inconsistent") }
            return project
        }
        let project = ProjectRecord(id: UUID(), ownerID: ownerID, name: normalized, summary: summary, version: 1, updatedAt: now)
        projects[project.id] = project
        idempotency[scope] = IdempotencyRecord(payloadHash: payloadHash, projectID: project.id, expiresAt: now.addingTimeInterval(24 * 3600))
        return project
    }

    public func listProjects(ownerID: UUID, cursor: String?, limit: Int) throws -> ListEnvelope<ProjectRecord> {
        guard (1...100).contains(limit) else { throw BackendError.invalidInput("limit") }
        let sorted = projects.values.filter { $0.ownerID == ownerID }.sorted { ($0.updatedAt, $0.id.uuidString) > ($1.updatedAt, $1.id.uuidString) }
        let start = cursor.flatMap(Int.init) ?? 0
        guard start >= 0, start <= sorted.count else { throw BackendError.invalidInput("cursor") }
        let end = min(sorted.count, start + limit)
        return ListEnvelope(items: Array(sorted[start..<end]), nextCursor: end < sorted.count ? String(end) : nil)
    }

    public func createTask(ownerID: UUID, projectID: UUID, title: String, notes: String, now: Date = .now) throws -> TaskRecord {
        guard let project = projects[projectID] else { throw BackendError.notFound }
        guard project.ownerID == ownerID else { throw BackendError.forbidden }
        let title = title.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !title.isEmpty, title.count <= 240, notes.count <= 10_000 else { throw BackendError.invalidInput("task") }
        let task = TaskRecord(id: UUID(), projectID: projectID, title: title, notes: notes, status: "backlog", dueAt: nil, version: 1, updatedAt: now)
        tasks[task.id] = task
        return task
    }

    public func listTasks(ownerID: UUID, projectID: UUID, cursor: String?, limit: Int) throws -> ListEnvelope<TaskRecord> {
        guard let project = projects[projectID] else { throw BackendError.notFound }
        guard project.ownerID == ownerID else { throw BackendError.forbidden }
        guard (1...100).contains(limit) else { throw BackendError.invalidInput("limit") }
        let sorted = tasks.values.filter { $0.projectID == projectID }.sorted { ($0.updatedAt, $0.id.uuidString) > ($1.updatedAt, $1.id.uuidString) }
        let start = cursor.flatMap(Int.init) ?? 0
        guard start >= 0, start <= sorted.count else { throw BackendError.invalidInput("cursor") }
        let end = min(sorted.count, start + limit)
        return ListEnvelope(items: Array(sorted[start..<end]), nextCursor: end < sorted.count ? String(end) : nil)
    }

    public func search(ownerID: UUID, query: String, limit: Int = 50) throws -> [TaskRecord] {
        let normalized = query.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        guard !normalized.isEmpty, normalized.count <= 200, (1...100).contains(limit) else { throw BackendError.invalidInput("query") }
        let ownedProjectIDs = Set(projects.values.filter { $0.ownerID == ownerID }.map(\.id))
        return tasks.values.filter { ownedProjectIDs.contains($0.projectID) && ($0.title.lowercased().contains(normalized) || $0.notes.lowercased().contains(normalized)) }.prefix(limit).map { $0 }
    }

    private func createSession(account: Account, now: Date) -> SessionTokens {
        let access = UUID().uuidString.replacingOccurrences(of: "-", with: "")
        let refresh = UUID().uuidString + UUID().uuidString
        let expires = now.addingTimeInterval(3600)
        sessions[access] = AccessSession(accountID: account.id, refreshToken: refresh, expiresAt: expires)
        refreshToAccess[refresh] = access
        return SessionTokens(accessToken: access, refreshToken: refresh, expiresAt: expires, user: AccountSummary(id: account.id, email: account.email, displayName: account.displayName))
    }
}
