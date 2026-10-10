#if canImport(SwiftUI)
import SwiftUI

public enum ProductButtonRole: Sendable {
    case primary, secondary, destructive, borderless, icon
    public var nativeRole: ButtonRole? { self == .destructive ? .destructive : nil }
}

public struct ProductButton<Label: View>: View {
    private let role: ProductButtonRole
    private let action: @MainActor () -> Void
    private let label: Label

    public init(role: ProductButtonRole = .primary, action: @escaping @MainActor () -> Void, @ViewBuilder label: () -> Label) {
        self.role = role
        self.action = action
        self.label = label()
    }

    private var button: some View {
        Button(role: role.nativeRole, action: action) {
            label.frame(minHeight: AccessibilityMinimums.touchTarget)
        }
    }

    @ViewBuilder public var body: some View {
        switch role {
        case .primary, .destructive: button.buttonStyle(.borderedProminent)
        case .secondary: button.buttonStyle(.bordered)
        case .borderless, .icon: button.buttonStyle(.borderless)
        }
    }
}
public extension ProductButton where Label == Text {
    init(_ title: String, role: ProductButtonRole = .primary, action: @escaping @MainActor () -> Void) {
        self.init(role: role, action: action) { Text(title) }
    }
}

public extension ProductButton where Label == SwiftUI.Label<Text, Image> {
    init(_ title: String, role: ProductButtonRole = .primary, systemImage: String, action: @escaping @MainActor () -> Void) {
        self.init(role: role, action: action) { SwiftUI.Label(title, systemImage: systemImage) }
    }
}
#endif
