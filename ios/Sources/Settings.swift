import SwiftUI

/// The choices shared by first-launch setup and the settings sheet.
struct SettingsForm: View {
    @Binding var enabled: Set<String>
    @Binding var lock: Bool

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
            SettingsForm(enabled: $enabled, lock: $lock)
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
