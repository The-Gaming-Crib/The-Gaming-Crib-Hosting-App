import SwiftUI

/// The choices shared by first-launch setup and the settings sheet.
struct SettingsForm: View {
    @Binding var enabled: Set<String>
    @Binding var lock: Bool
    var showLogins = false

    private func binding(for id: String) -> Binding<Bool> {
        Binding(
            get: { enabled.contains(id) },
            set: { on in
                if on { enabled.insert(id) } else { enabled.remove(id) }
            }
        )
    }

    var body: some View {
        Form {
            Section(header: Text("Panels to show"),
                    footer: Text("If you pick one, the app opens it straight away. Pick at least one.")) {
                ForEach(Panel.all) { panel in
                    Toggle(panel.title, isOn: binding(for: panel.id))
                }
            }
            Section(footer: Text("Asks for Face ID, Touch ID or your passcode when you open the app.")) {
                Toggle("App lock", isOn: $lock)
            }
            if showLogins {
                Section(header: Text("Auto login"),
                        footer: Text("After you sign in once, the app can sign you in again. Saved logins stay in this device's Keychain.")) {
                    ForEach(Panel.all) { panel in
                        NavigationLink(destination: LoginEditor(panel: panel)) {
                            Text("Auto login: \(panel.title)")
                        }
                    }
                }
            }
        }
    }
}

struct SetupView: View {
    @ObservedObject var settings: AppSettings
    @State private var enabled = Set(Panel.all.map { $0.id })
    @State private var lock = false

    var body: some View {
        NavigationView {
            VStack(spacing: 0) {
                Text("Welcome to The Gaming Crib Hosting")
                    .font(.title2).bold()
                    .multilineTextAlignment(.center)
                    .padding()
                SettingsForm(enabled: $enabled, lock: $lock)
                Button("Get started") {
                    settings.enabled = enabled
                    settings.lockEnabled = lock
                    settings.setupDone = true
                }
                .buttonStyle(.borderedProminent)
                .disabled(enabled.isEmpty)
                .padding()
            }
            .navigationBarHidden(true)
        }
        .navigationViewStyle(.stack)
    }
}

struct SettingsView: View {
    @ObservedObject var settings: AppSettings
    @Environment(\.presentationMode) private var presentation
    @State private var enabled: Set<String> = []
    @State private var lock = false

    var body: some View {
        NavigationView {
            SettingsForm(enabled: $enabled, lock: $lock, showLogins: true)
                .navigationTitle("Settings")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .navigationBarLeading) {
                        // Leaves without saving.
                        Button { presentation.wrappedValue.dismiss() } label: { Image(systemName: "xmark") }
                    }
                    ToolbarItem(placement: .navigationBarTrailing) {
                        Button("Save") {
                            settings.enabled = enabled
                            settings.lockEnabled = lock
                            presentation.wrappedValue.dismiss()
                        }
                        .disabled(enabled.isEmpty)
                    }
                }
        }
        .navigationViewStyle(.stack)
        .onAppear {
            enabled = settings.enabled
            lock = settings.lockEnabled
        }
    }
}

/// Change, turn off or forget one panel's saved login.
struct LoginEditor: View {
    let panel: Panel
    @Environment(\.presentationMode) private var presentation
    @State private var auto = true
    @State private var name = ""
    @State private var password = ""
    @State private var hasPassword = false

    var body: some View {
        Form {
            Section {
                Toggle("Log me in automatically", isOn: $auto)
                TextField("Username or email", text: $name)
                    .textContentType(.username)
                    .autocapitalization(.none)
                    .disableAutocorrection(true)
                SecureField(hasPassword ? "Password saved (type to change it)" : "Password", text: $password)
            }
            Section {
                Button("Save login") {
                    Logins.setAuto(auto, panel.id)
                    Vault.save(name, key: "user." + panel.id)
                    if !password.isEmpty { Vault.save(password, key: "pass." + panel.id) }
                    NotificationCenter.default.post(name: .tgcReload, object: panel.id)
                    presentation.wrappedValue.dismiss()
                }
                Button("Forget saved login") {
                    Logins.forget(panel.id)
                    NotificationCenter.default.post(name: .tgcReload, object: panel.id)
                    presentation.wrappedValue.dismiss()
                }
                .foregroundColor(.red)
            }
        }
        .navigationTitle(panel.title)
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            auto = Logins.auto(panel.id)
            name = Logins.name(panel.id)
            hasPassword = Logins.hasPassword(panel.id)
        }
    }
}
