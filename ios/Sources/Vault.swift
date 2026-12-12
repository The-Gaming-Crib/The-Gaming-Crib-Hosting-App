import Foundation
import Security

/// Saved logins live in the iOS Keychain, which encrypts them and keeps them on this device only.
enum Vault {
    private static let service = "net.thegamingcrib.panel"

    private static func query(_ key: String) -> [String: Any] {
        [kSecClass as String: kSecClassGenericPassword,
         kSecAttrService as String: service,
         kSecAttrAccount as String: key]
    }

    static func save(_ value: String, key: String) {
        SecItemDelete(query(key) as CFDictionary)
        var item = query(key)
        item[kSecValueData as String] = Data(value.utf8)
        item[kSecAttrAccessible as String] = kSecAttrAccessibleWhenUnlockedThisDeviceOnly
        SecItemAdd(item as CFDictionary, nil)
    }

    static func read(_ key: String) -> String {
        var item = query(key)
        item[kSecReturnData as String] = true
        item[kSecMatchLimit as String] = kSecMatchLimitOne
        var result: AnyObject?
        guard SecItemCopyMatching(item as CFDictionary, &result) == errSecSuccess,
              let data = result as? Data else { return "" }
        return String(data: data, encoding: .utf8) ?? ""
    }

    static func remove(_ key: String) {
        SecItemDelete(query(key) as CFDictionary)
    }
}

/// Each panel's auto login choices.
enum Logins {
    static func auto(_ id: String) -> Bool {
        UserDefaults.standard.object(forKey: "auto." + id) as? Bool ?? true
    }

    static func setAuto(_ on: Bool, _ id: String) {
        UserDefaults.standard.set(on, forKey: "auto." + id)
    }

    static func name(_ id: String) -> String { Vault.read("user." + id) }
    static func secret(_ id: String) -> String { Vault.read("pass." + id) }
    static func hasPassword(_ id: String) -> Bool { !secret(id).isEmpty }

    static func forget(_ id: String) {
        Vault.remove("user." + id)
        Vault.remove("pass." + id)
    }
}

extension Notification.Name {
    /// Posted with a panel id when its login settings change, so its page loads again.
    static let tgcReload = Notification.Name("tgcReload")
}
