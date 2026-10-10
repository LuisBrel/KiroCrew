#if canImport(SwiftUI)
import SwiftUI

public struct AccessibleLoadingState: View {
    private let label: String
    public init(_ label: String = "Loading") { self.label = label }
    public var body: some View {
        ProgressView(label)
            .controlSize(.large)
            .accessibilityValue("In progress")
    }
}
#endif
