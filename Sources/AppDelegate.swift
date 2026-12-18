import AppKit
import Foundation

final class AppDelegate: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private var statusItem: NSStatusItem!
    private let menu = NSMenu()
    private var firedCount = 0
    private var lastEventText: String?
    private let supportDir = NSHomeDirectory() + "/Library/Application Support/AISoundAlert"

    private var logURL: URL {
        URL(fileURLWithPath: supportDir + "/events.log")
    }

    // MARK: - 生命周期
    func applicationDidFinishLaunching(_ notification: Notification) {
        try? FileManager.default.createDirectory(atPath: supportDir, withIntermediateDirectories: true)

        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        if let button = statusItem.button {
            button.image = IconFactory.menuBarIcon()
            button.toolTip = "AI 提示音"
            button.setAccessibilityLabel("AI 提示音")
        }
        menu.delegate = self
        statusItem.menu = menu

        AlertEngine.shared.onEvent = { [weak self] ev in
            self?.fire(ev)
        }
        AlertEngine.shared.start()

        appendLog("---- 启动 AI 提示音 ----")
    }

    // MARK: - 事件处理
    private func fire(_ ev: AlertEvent) {
        let slot = Slot.slot(for: ev.source, kind: ev.kind)
        let num = Settings.shared.sound(for: slot)
        let name = SoundLibrary.shared.item(num)?.name ?? "未知音效"
        let stamp = Self.timeString()
        lastEventText = "\(stamp)  \(ev.source.rawValue) · \(ev.kind.label)"

        if Settings.shared.enabled {
            SoundLibrary.shared.play(num: num)
            firedCount += 1
            appendLog("\(stamp)  [\(ev.source.rawValue)] \(ev.kind.label)（\(ev.detail)）→ 播放 \(String(format: "%02d", num)) \(name)")
        } else {
            appendLog("\(stamp)  [\(ev.source.rawValue)] \(ev.kind.label)（\(ev.detail)）→ 已静音，未播放")
        }
    }

    private func appendLog(_ text: String) {
        let url = logURL
        if !FileManager.default.fileExists(atPath: url.path) {
            FileManager.default.createFile(atPath: url.path, contents: nil)
        }
        guard let fh = try? FileHandle(forWritingTo: url) else { return }
        defer { try? fh.close() }
        _ = try? fh.seekToEnd()
        if let data = (text + "\n").data(using: .utf8) {
            try? fh.write(contentsOf: data)
        }
    }

    private static func timeString() -> String {
        let f = DateFormatter()
        f.dateFormat = "yyyy-MM-dd HH:mm:ss"
        return f.string(from: Date())
    }

    // MARK: - 菜单
    func menuNeedsUpdate(_ menu: NSMenu) {
        rebuildMenu()
    }

    private func rebuildMenu() {
        menu.removeAllItems()

        let titleItem = NSMenuItem(title: "AI 提示音", action: nil, keyEquivalent: "")
        titleItem.isEnabled = false
        titleItem.attributedTitle = NSAttributedString(
            string: "AI 提示音",
            attributes: [.font: NSFont.boldSystemFont(ofSize: 14)]
        )
        menu.addItem(titleItem)

        var statusLine = "监听中 · 今日已响 \(firedCount) 次"
        if !Settings.shared.enabled { statusLine = "已静音（仅记录事件）" }
        let statusItemLine = NSMenuItem(title: statusLine, action: nil, keyEquivalent: "")
        statusItemLine.isEnabled = false
        statusItemLine.attributedTitle = NSAttributedString(
            string: statusLine,
            attributes: [.font: NSFont.systemFont(ofSize: 11), .foregroundColor: NSColor.secondaryLabelColor]
        )
        menu.addItem(statusItemLine)

        if let last = lastEventText {
            let l = NSMenuItem(title: last, action: nil, keyEquivalent: "")
            l.isEnabled = false
            l.attributedTitle = NSAttributedString(
                string: "最近：\(last)",
                attributes: [.font: NSFont.systemFont(ofSize: 11), .foregroundColor: NSColor.secondaryLabelColor]
            )
            menu.addItem(l)
        }

        menu.addItem(.separator())

        let enableItem = NSMenuItem(title: "启用提示音", action: #selector(toggleEnabled), keyEquivalent: "e")
        enableItem.target = self
        enableItem.state = Settings.shared.enabled ? .on : .off
        menu.addItem(enableItem)

        menu.addItem(.separator())

        for group in [AlertSource.chatgpt, AlertSource.workbuddy] {
            let head = NSMenuItem(title: group.rawValue, action: nil, keyEquivalent: "")
            head.isEnabled = false
            head.attributedTitle = NSAttributedString(
                string: group.rawValue,
                attributes: [.font: NSFont.systemFont(ofSize: 11, weight: .semibold), .foregroundColor: NSColor.secondaryLabelColor]
            )
            menu.addItem(head)

            for kind in [AlertKind.finish, AlertKind.confirm] {
                let slot = Slot.slot(for: group, kind: kind)
                let cur = Settings.shared.sound(for: slot)
                let label = "    \(kind.label)时"
                let mi = NSMenuItem(title: label, action: nil, keyEquivalent: "")
                mi.submenu = makeSoundMenu(for: slot, current: cur)
                let attr = NSMutableAttributedString(string: label)
                let sub = "  \(SoundLibrary.shared.title(for: cur))"
                attr.append(NSAttributedString(
                    string: sub,
                    attributes: [.foregroundColor: NSColor.secondaryLabelColor]
                ))
                mi.attributedTitle = attr
                menu.addItem(mi)
            }
        }

        menu.addItem(.separator())

        let testItem = NSMenuItem(title: "测试播放", action: nil, keyEquivalent: "")
        let testMenu = NSMenu()
        for slot in Slot.allCases {
            let cur = Settings.shared.sound(for: slot)
            let mi = NSMenuItem(title: "\(slot.title)：\(SoundLibrary.shared.title(for: cur))", action: #selector(testPlay(_:)), keyEquivalent: "")
            mi.target = self
            mi.representedObject = "test|\(slot.rawValue)"
            testMenu.addItem(mi)
        }
        testItem.submenu = testMenu
        menu.addItem(testItem)

        let auditionItem = NSMenuItem(title: "完整音效试听页…", action: #selector(openAudition), keyEquivalent: "")
        auditionItem.target = self
        menu.addItem(auditionItem)

        let logItem = NSMenuItem(title: "查看事件日志", action: #selector(openLog), keyEquivalent: "")
        logItem.target = self
        menu.addItem(logItem)

        let loginItem = NSMenuItem(title: "开机自动启动", action: #selector(toggleLoginItem), keyEquivalent: "")
        loginItem.target = self
        loginItem.state = LoginItem.isEnabled ? .on : .off
        menu.addItem(loginItem)

        menu.addItem(.separator())

        let quitItem = NSMenuItem(title: "退出 AI 提示音", action: #selector(quitApp), keyEquivalent: "q")
        quitItem.target = self
        menu.addItem(quitItem)
    }

    private func makeSoundMenu(for slot: Slot, current: Int) -> NSMenu {
        let m = NSMenu()
        let reset = NSMenuItem(title: "恢复默认（\(String(format: "%02d", slot.defaultSound))）", action: #selector(pickSound(_:)), keyEquivalent: "")
        reset.target = self
        reset.representedObject = "reset|\(slot.rawValue)"
        m.addItem(reset)
        m.addItem(.separator())

        for it in SoundLibrary.shared.items {
            let title = String(format: "%02d · %@  ·  %@", it.num, it.name, it.tag)
            let mi = NSMenuItem(title: title, action: #selector(pickSound(_:)), keyEquivalent: "")
            mi.target = self
            mi.representedObject = "pick|\(slot.rawValue)|\(it.num)"
            mi.state = (it.num == current) ? .on : .off
            m.addItem(mi)
        }
        return m
    }

    // MARK: - 动作
    @objc private func toggleEnabled() {
        Settings.shared.enabled.toggle()
    }

    @objc private func pickSound(_ sender: NSMenuItem) {
        guard let rep = sender.representedObject as? String else { return }
        let parts = rep.split(separator: "|").map(String.init)
        guard parts.count >= 2, let slot = Slot(rawValue: parts[1]) else { return }

        if parts[0] == "reset" {
            Settings.shared.resetSound(for: slot)
            SoundLibrary.shared.play(num: Settings.shared.sound(for: slot))
            return
        }
        if parts[0] == "pick", parts.count >= 3, let num = Int(parts[2]) {
            Settings.shared.setSound(num, for: slot)
            SoundLibrary.shared.play(num: num)
            appendLog("设置 \(slot.title) → \(String(format: "%02d", num)) \(SoundLibrary.shared.item(num)?.name ?? "")")
        }
    }

    @objc private func testPlay(_ sender: NSMenuItem) {
        guard let rep = sender.representedObject as? String else { return }
        let parts = rep.split(separator: "|").map(String.init)
        guard parts.count >= 2, let slot = Slot(rawValue: parts[1]) else { return }
        SoundLibrary.shared.play(num: Settings.shared.sound(for: slot))
    }

    @objc private func openAudition() {
        if let url = Bundle.main.url(forResource: "audition", withExtension: "html") {
            NSWorkspace.shared.open(url)
        }
    }

    @objc private func openLog() {
        if !FileManager.default.fileExists(atPath: logURL.path) {
            FileManager.default.createFile(atPath: logURL.path, contents: nil)
        }
        NSWorkspace.shared.open(logURL)
    }

    @objc private func toggleLoginItem() {
        LoginItem.setEnabled(!LoginItem.isEnabled)
    }

    @objc private func quitApp() {
        NSApp.terminate(nil)
    }
}
