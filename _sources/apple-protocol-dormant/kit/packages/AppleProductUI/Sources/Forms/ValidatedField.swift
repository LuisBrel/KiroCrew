#if canImport(SwiftUI)
import SwiftUI

public struct ValidatedField: View {
    private let title: LocalizedStringKey
    @Binding private var text: String
    private let message: String?
    private let secure: Bool

    public init(_ title: LocalizedStringKey, text: Binding<String>, message: String? = nil, secure: Bool = false) {
        self.title = title
        _text = text
        self.message = message
        self.secure = secure
    }

    public var body: some View {
        VStack(alignment: .leading, spacing: SpacingToken.small.rawValue) {
            if secure { SecureField(title, text: $text) } else { TextField(title, text: $text) }
            if let message {
                Text(message)
                    .font(TypographyRole.caption.font)
                    .foregroundStyle(SemanticColorToken.destructive.color)
                    .accessibilityLabel("Error: \(message)")
            }
        }
    }
}
#endif
