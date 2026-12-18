import AppKit
import Foundation

struct SoundItem: Codable {
    let num: Int
    let file: String
    let name: String
    let desc: String
    let tag: String
}

/// 音效库：读取 bundle 里的 30 个 wav 与 manifest.json，负责播放与试听
final class SoundLibrary {
    static let shared = SoundLibrary()

    let items: [SoundItem]
    private let byNum: [Int: SoundItem]
    private var current: NSSound?
    private var currentURL: URL?

    private init() {
        var loaded: [SoundItem] = []
        if let url = Bundle.main.url(forResource: "manifest", withExtension: "json"),
           let data = try? Data(contentsOf: url),
           let list = try? JSONDecoder().decode([SoundItem].self, from: data) {
            loaded = list
        }
        items = loaded.sorted { $0.num < $1.num }
        var m: [Int: SoundItem] = [:]
        for it in items { m[it.num] = it }
        byNum = m
    }

    func item(_ num: Int) -> SoundItem? { byNum[num] }

    func url(for num: Int) -> URL? {
        guard let it = byNum[num] else { return nil }
        return Bundle.main.url(forResource: it.file.replacingOccurrences(of: ".wav", with: ""),
                               withExtension: "wav", subdirectory: "sounds")
    }

    func title(for num: Int) -> String {
        guard let it = byNum[num] else { return "未设置" }
        return String(format: "%02d · %@", it.num, it.name)
    }

    /// 播放指定编号；会打断上一条
    func play(num: Int) {
        guard let url = url(for: num) else { return }
        DispatchQueue.main.async { [weak self] in
            guard let self = self else { return }
            self.current?.stop()
            let s = NSSound(contentsOf: url, byReference: true)
            s?.volume = 1.0
            self.current = s
            self.currentURL = url
            s?.play()
        }
    }

    /// 播放任意 URL（试听页或临时文件）
    func play(url: URL) {
        DispatchQueue.main.async { [weak self] in
            guard let self = self else { return }
            self.current?.stop()
            let s = NSSound(contentsOf: url, byReference: true)
            s?.volume = 1.0
            self.current = s
            self.currentURL = url
            s?.play()
        }
    }
}
