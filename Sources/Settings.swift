import Foundation

enum AlertSource: String {
    case chatgpt = "ChatGPT"
    case workbuddy = "WorkBuddy"
}

enum AlertKind: String {
    case finish
    case confirm

    var label: String {
        switch self {
        case .finish: return "完成"
        case .confirm: return "需要确认"
        }
    }
}

/// 四个音效槽位：两个应用 ×（完成 / 需要确认）
enum Slot: String, CaseIterable {
    case chatgptFinish = "chatgpt.finish"
    case chatgptConfirm = "chatgpt.confirm"
    case workbuddyFinish = "workbuddy.finish"
    case workbuddyConfirm = "workbuddy.confirm"

    var source: AlertSource {
        switch self {
        case .chatgptFinish, .chatgptConfirm: return .chatgpt
        case .workbuddyFinish, .workbuddyConfirm: return .workbuddy
        }
    }

    var kind: AlertKind {
        switch self {
        case .chatgptFinish, .workbuddyFinish: return .finish
        case .chatgptConfirm, .workbuddyConfirm: return .confirm
        }
    }

    var title: String { "\(source.rawValue) · \(kind.label)" }

    var defaultSound: Int {
        switch self {
        case .chatgptFinish, .chatgptConfirm: return 28
        case .workbuddyFinish, .workbuddyConfirm: return 9
        }
    }

    var storageKey: String { "sound." + rawValue }

    static func slot(for source: AlertSource, kind: AlertKind) -> Slot {
        switch (source, kind) {
        case (.chatgpt, .finish): return .chatgptFinish
        case (.chatgpt, .confirm): return .chatgptConfirm
        case (.workbuddy, .finish): return .workbuddyFinish
        case (.workbuddy, .confirm): return .workbuddyConfirm
        }
    }
}

final class Settings {
    static let shared = Settings()
    private let defaults = UserDefaults.standard

    private enum Key {
        static let enabled = "enabled"
        static let fired = "firedCount"
    }

    private init() {
        defaults.register(defaults: [Key.enabled: true])
    }

    var enabled: Bool {
        get { defaults.bool(forKey: Key.enabled) }
        set { defaults.set(newValue, forKey: Key.enabled) }
    }

    func sound(for slot: Slot) -> Int {
        if let v = defaults.object(forKey: slot.storageKey) as? Int, v > 0 { return v }
        return slot.defaultSound
    }

    func setSound(_ num: Int, for slot: Slot) {
        defaults.set(num, forKey: slot.storageKey)
    }

    func resetSound(for slot: Slot) {
        defaults.removeObject(forKey: slot.storageKey)
    }
}
