import SwiftUI

/// Keeps one web view per panel alive for the life of the app.
final class Models {
    private var models: [String: WebModel] = [:]

    func model(for panel: Panel) -> WebModel {
        if let existing = models[panel.id] { return existing }
        let created = WebModel(panel: panel)
        models[panel.id] = created
        return created
    }
}

struct RootView: View {
    @StateObject private var settings = AppSettings()
    @StateObject private var locker = Locker()
    @StateObject private var health = Health()
    @Environment(\.scenePhase) private var phase
    @State private var models = Models()
    @State private var selected = ""
    @State private var showSettings = false

    var body: some View {
        ZStack {
            if settings.setupDone {
                mainView
            } else {
                SetupView(settings: settings)
            }
            if settings.lockEnabled && (locker.locked || phase != .active) {
                LockView(locker: locker, name: settings.displayName)
            }
        }
        .onAppear {
            if settings.lockEnabled { locker.locked = true; locker.unlock() }
            health.start(settings.panels)
        }
        .onChange(of: phase) { newPhase in
            if newPhase == .background && settings.lockEnabled { locker.locked = true }
            if newPhase == .active { locker.unlock() }
        }
        .onChange(of: settings.enabled) { _ in
            health.start(settings.panels)
        }
        .sheet(isPresented: $showSettings) {
            SettingsView(settings: settings)
        }
    }

    @ViewBuilder
    private var mainView: some View {
        let panels = settings.panels
        if panels.isEmpty {
            VStack(spacing: 16) {
                Text("No panels are turned on.")
                Button("Open settings") { showSettings = true }
            }
        } else {
            let current = panels.first { $0.id == selected } ?? panels[0]
            VStack(spacing: 0) {
                header(panels: panels, current: current)
                banner(panels: panels)
                ZStack {
                    ForEach(panels) { panel in
                        PanelView(model: models.model(for: panel))
                            .opacity(panel.id == current.id ? 1 : 0)
                            .allowsHitTesting(panel.id == current.id)
                    }
                }
            }
        }
    }

    private func header(panels: [Panel], current: Panel) -> some View {
        HStack {
            if panels.count > 1 {
                Picker("Panel", selection: Binding(get: { current.id }, set: { selected = $0 })) {
                    ForEach(panels) { panel in Text(panel.title).tag(panel.id) }
                }
                .pickerStyle(.segmented)
            } else {
                Text(settings.displayName).font(.headline).lineLimit(1)
                Spacer()
            }
            Button { showSettings = true } label: {
                Image(systemName: "gearshape").imageScale(.large)
            }
            .padding(.leading, 8)
        }
        .padding(.horizontal)
        .padding(.vertical, 6)
        .background(Color(UIColor.secondarySystemBackground))
    }

    @ViewBuilder
    private func banner(panels: [Panel]) -> some View {
        let names = panels.filter { health.down.contains($0.id) }.map { $0.title }
        if !names.isEmpty {
            Text("\(names.joined(separator: " and ")) looks down right now")
                .font(.footnote).bold()
                .foregroundColor(.white)
                .frame(maxWidth: .infinity)
                .padding(8)
                .background(Color.red)
        }
    }
}
