import Foundation

public enum TaskSearch {
    public static func filter(_ tasks: [TaskItem], query: String) -> [TaskItem] {
        let normalized = query.trimmingCharacters(in: .whitespacesAndNewlines).folding(options: [.caseInsensitive, .diacriticInsensitive], locale: .current)
        guard !normalized.isEmpty else { return tasks }
        return tasks.filter { task in
            [task.title, task.notes, task.status.rawValue].contains { value in
                value.folding(options: [.caseInsensitive, .diacriticInsensitive], locale: .current).contains(normalized)
            }
        }
    }
}
