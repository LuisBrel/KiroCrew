import Foundation

public enum ProductDestination: Hashable, Codable, Sendable {
    case project(UUID)
    case task(projectID: UUID, taskID: UUID)
    case search(query: String)
    case settings
}
