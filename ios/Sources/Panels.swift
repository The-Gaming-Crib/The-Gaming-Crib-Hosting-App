import Foundation

struct Panel: Identifiable, Hashable {
    let id: String
    let title: String
    let url: URL

    static let all: [Panel] = [
        Panel(id: "games", title: "Game servers", url: URL(string: "https://panel.thegamingcrib.net")!),
        Panel(id: "web", title: "Web hosting", url: URL(string: "https://hestia.thegamingcrib.net")!)
    ]
}

/// What the person chose in setup and settings, kept on the device.
final class AppSettings: ObservableObject {
    private let defaults = UserDefaults.standard

    @Published var setupDone: Bool {
        didSet { defaults.set(setupDone, forKey: "setupDone") }
    }
    @Published var lockEnabled: Bool {
        didSet { defaults.set(lockEnabled, forKey: "lockEnabled") }
    }
    @Published var enabled: Set<String> {
        didSet { defaults.set(Array(enabled).sorted(), forKey: "enabledPanels") }
    }

    static let defaultName = "The Gaming Crib Hosting"

    @Published var appName: String {
        didSet { defaults.set(appName, forKey: "appName") }
    }

    /// The name to show: the chosen one, or the default when empty.
    var displayName: String { appName.isEmpty ? AppSettings.defaultName : appName }

    init() {
        appName = defaults.string(forKey: "appName") ?? ""
        setupDone = defaults.bool(forKey: "setupDone")
        lockEnabled = defaults.bool(forKey: "lockEnabled")
        enabled = Set(defaults.stringArray(forKey: "enabledPanels") ?? Panel.all.map { $0.id })
    }

    var panels: [Panel] {
        Panel.all.filter { enabled.contains($0.id) }
    }
}
