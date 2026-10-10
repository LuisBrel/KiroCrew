#if canImport(SwiftUI)
import SwiftUI

public struct ProductEmptyState<ActionLabel: View>: View {
    private let title: String
    private let message: String
    private let image: String
    private let actionLabel: ActionLabel
    private let action: @MainActor () -> Void

    public init(title: String, message: String, image: String, action: @escaping @MainActor () -> Void, @ViewBuilder actionLabel: () -> ActionLabel) {
        self.title = title; self.message = message; self.image = image; self.action = action; self.actionLabel = actionLabel()
    }

    public var body: some View {
        ContentUnavailableView {
            Label(title, systemImage: image)
        } description: {
            Text(message)
        } actions: {
            ProductButton(action: action) { actionLabel }
        }
    }
}
#endif
