import Foundation
import Combine
import FieldBriefCore

/// UI demonstration only; deliberately labeled, not durable storage.
@MainActor
final class DemoStore: ObservableObject {
    @Published private(set) var jobs: [Job] = [
        Job(title: "Sample: door adjustment", clientLabel: "Example property manager",
            siteLabel: "Synthetic site — no real customer",
            observations: [Observation(title: "Door latch", note:
                "Sample note: user records what was observed and done. No work is independently verified.")])
    ]
    func add(title: String) throws {
        let job = Job(title: title.trimmingCharacters(in: .whitespacesAndNewlines))
        try job.validate()
        jobs.append(job)
    }
}
