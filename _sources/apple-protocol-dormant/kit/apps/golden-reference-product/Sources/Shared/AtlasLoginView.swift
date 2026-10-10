#if canImport(SwiftUI)
import SwiftUI
import AppleProductUI

struct AtlasLoginView: View {
    @Bindable var model: AtlasAppModel
    @State private var email = "developer@example.com"
    @State private var password = "development-password"
    @State private var submitting = false

    var body: some View {
        Form {
            Section {
                TextField("Email", text: $email).textContentType(.emailAddress)
                    .accessibilityIdentifier("login.email")
                SecureField("Password", text: $password).textContentType(.password)
                    .accessibilityIdentifier("login.password")
            } header: { Text("Development sign in") }
            ProductButton(submitting ? "Signing in…" : "Sign in", role: .primary) {
                submitting = true
                Task { await model.signIn(email: email, password: password); submitting = false }
            }
            .disabled(submitting)
            .accessibilityIdentifier("login.submit")
            Text("Local development credentials are fixtures. Production authentication requires TLS and approved identity configuration.")
                .font(.footnote).foregroundStyle(.secondary)
        }
        .formStyle(.grouped)
        .frame(maxWidth: 520)
        .navigationTitle("Sign in to Atlas")
    }
}
#endif
