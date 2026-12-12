import SwiftUI
import LocalAuthentication

/// App lock using Face ID, Touch ID or the device passcode. iOS does the checking; the app never sees the result data.
final class Locker: ObservableObject {
    @Published var locked = false
    private var busy = false

    func unlock() {
        guard locked, !busy else { return }
        busy = true
        let context = LAContext()
        var error: NSError?
        guard context.canEvaluatePolicy(.deviceOwnerAuthentication, error: &error) else {
            // The device has no passcode, so there is nothing to unlock with.
            busy = false
            locked = false
            return
        }
        context.evaluatePolicy(.deviceOwnerAuthentication, localizedReason: "Unlock The Gaming Crib Hosting") { success, _ in
            DispatchQueue.main.async {
                self.busy = false
                if success { self.locked = false }
            }
        }
    }
}

struct LockView: View {
    @ObservedObject var locker: Locker
    var name: String = AppSettings.defaultName

    var body: some View {
        ZStack {
            Color(UIColor.systemBackground).ignoresSafeArea()
            VStack(spacing: 20) {
                Image(systemName: "lock.fill").font(.system(size: 44))
                Text(name).font(.headline)
                Button("Unlock") { locker.unlock() }
                    .buttonStyle(.borderedProminent)
            }
        }
    }
}
