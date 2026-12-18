import Foundation

struct AlertEvent {
    let source: AlertSource
    let kind: AlertKind
    let detail: String
}

/// 轮询单个目录树下的 .jsonl 追加内容，把新增的每一行（JSON 对象）回调出去。
/// 启动时先记录已有文件的大小，不追溯历史；之后只处理新写入的行。
final class JSONLWatcher {
    let root: String
    var onLine: ((String, [String: Any]) -> Void)?

    private let queue = DispatchQueue(label: "com.bean.aisoundalert.watcher", qos: .utility)
    private var timer: DispatchSourceTimer?
    private var offsets: [String: UInt64] = [:]
    private var seeded = false
    private let fm = FileManager.default

    init(root: String) {
        self.root = root
    }

    func start() {
        let t = DispatchSource.makeTimerSource(queue: queue)
        t.schedule(deadline: .now() + 0.35, repeating: 0.45, leeway: .milliseconds(150))
        t.setEventHandler { [weak self] in self?.tick() }
        timer = t
        t.resume()
    }

    private func tick() {
        guard let en = fm.enumerator(atPath: root) else { return }
        var files: [String] = []
        for case let rel as String in en {
            guard rel.hasSuffix(".jsonl") else { continue }
            let full = (root as NSString).appendingPathComponent(rel)
            if let attrs = try? fm.attributesOfItem(atPath: full),
               let type = attrs[.type] as? FileAttributeType, type == .typeRegular {
                files.append(full)
            }
        }

        if !seeded {
            for f in files {
                if let attrs = try? fm.attributesOfItem(atPath: f),
                   let sz = attrs[.size] as? NSNumber {
                    offsets[f] = sz.uint64Value
                }
            }
            seeded = true
            return
        }

        var seen = Set<String>()
        for f in files {
            seen.insert(f)
            guard let attrs = try? fm.attributesOfItem(atPath: f),
                  let szNum = attrs[.size] as? NSNumber else { continue }
            let size = szNum.uint64Value
            let start = offsets[f] ?? 0

            if size < start {
                // 文件被截断/重建，重新从 0 开始跟踪
                offsets[f] = 0
                continue
            }
            if size == start { continue }

            // 新出现的超大文件（多半是带历史的恢复会话），直接跳到末尾，不追溯
            if offsets[f] == nil && size > 512 * 1024 {
                offsets[f] = size
                continue
            }

            let (lines, newOffset) = readNewLines(f, from: start)
            offsets[f] = newOffset
            if lines.isEmpty { continue }
            var processed = 0
            for line in lines {
                processed += 1
                if processed > 300 { break }
                guard let data = line.data(using: .utf8),
                      let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { continue }
                onLine?(f, obj)
            }
        }

        let gone = offsets.keys.filter { !seen.contains($0) }
        for k in gone { offsets.removeValue(forKey: k) }
    }

    /// 只消费到最后一个换行符，半行留待下次
    private func readNewLines(_ path: String, from offset: UInt64) -> ([String], UInt64) {
        guard let fh = FileHandle(forReadingAtPath: path) else { return ([], offset) }
        defer { try? fh.close() }
        do {
            try fh.seek(toOffset: offset)
            guard let data = try fh.readToEnd(), !data.isEmpty else { return ([], offset) }
            guard let nl = data.lastIndex(of: 0x0A) else { return ([], offset) }
            let consumed = UInt64(data.distance(from: data.startIndex, to: nl) + 1)
            let chunk = data.prefix(through: nl)
            let text = String(decoding: chunk, as: UTF8.self)
            let lines = text.split(separator: "\n", omittingEmptySubsequences: true).map(String.init)
            return (lines, offset + consumed)
        } catch {
            return ([], offset)
        }
    }
}

/// 事件引擎：监听 WorkBuddy 与 ChatGPT(Codex) 的会话记录，产出「完成 / 需要确认」事件
final class AlertEngine {
    static let shared = AlertEngine()

    var onEvent: ((AlertEvent) -> Void)?

    private let workbuddy = JSONLWatcher(root: NSHomeDirectory() + "/.workbuddy/projects")
    private let codex = JSONLWatcher(root: NSHomeDirectory() + "/.codex/sessions")
    private let lock = NSLock()
    private var lastEmit: [String: Date] = [:]
    private var started = false

    private init() {}

    func start() {
        guard !started else { return }
        started = true

        workbuddy.onLine = { [weak self] _, obj in
            self?.handleWorkBuddy(obj)
        }
        codex.onLine = { [weak self] _, obj in
            self?.handleCodex(obj)
        }
        workbuddy.start()
        codex.start()
    }

    // MARK: WorkBuddy 会话事件
    private func handleWorkBuddy(_ obj: [String: Any]) {
        guard let type = obj["type"] as? String else { return }
        if type == "acp-terminal-state" {
            let stop = obj["stopReason"] as? String ?? ""
            if stop == "end_turn" {
                emit(AlertEvent(source: .workbuddy, kind: .finish, detail: "回合结束"))
            } else if stop == "error" {
                emit(AlertEvent(source: .workbuddy, kind: .finish, detail: "异常结束"))
            }
            // cancelled：用户主动停止，不响
        } else if type == "function_call" {
            let name = (obj["name"] as? String ?? "").lowercased()
            if name.contains("askuserquestion") {
                emit(AlertEvent(source: .workbuddy, kind: .confirm, detail: "正在等你回答问题"))
            } else if name.contains("exitplanmode") {
                emit(AlertEvent(source: .workbuddy, kind: .confirm, detail: "计划等待确认"))
            }
        }
    }

    // MARK: ChatGPT(Codex 桌面端) 会话事件
    private func handleCodex(_ obj: [String: Any]) {
        guard let type = obj["type"] as? String else { return }
        if type == "event_msg" {
            let payload = obj["payload"] as? [String: Any] ?? [:]
            if (payload["type"] as? String) == "task_complete" {
                emit(AlertEvent(source: .chatgpt, kind: .finish, detail: "回合结束"))
            }
            return
        }
        if type == "response_item" {
            let payload = obj["payload"] as? [String: Any] ?? [:]
            let ptype = payload["type"] as? String ?? ""
            let name = (payload["name"] as? String ?? "").lowercased()
            if ptype == "custom_tool_call" || ptype == "function_call" {
                if name.contains("request_user_input") || name.contains("ask_user_question") || name.contains("askuserquestion") {
                    emit(AlertEvent(source: .chatgpt, kind: .confirm, detail: "正在等你输入/确认"))
                }
            }
        }
    }

    /// 0.9 秒内同源同类型的重复事件合并，避免一次动作连响
    private func emit(_ ev: AlertEvent) {
        let key = "\(ev.source.rawValue).\(ev.kind.rawValue)"
        lock.lock()
        let now = Date()
        if let last = lastEmit[key], now.timeIntervalSince(last) < 0.9 {
            lock.unlock()
            return
        }
        lastEmit[key] = now
        lock.unlock()

        DispatchQueue.main.async { [weak self] in
            self?.onEvent?(ev)
        }
    }
}
