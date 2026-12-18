# AI 提示音

<img src="https://raw.githubusercontent.com/Phil520/ai-sound-alert/main/docs/icon.png" width="120" alt="AI 提示音图标">

macOS 菜单栏小工具：**ChatGPT 或 WorkBuddy 跑完一轮、或停下来等你确认时，播一个 1 秒音效。**

不用一直盯着屏幕等 AI 干活；去接杯水、回条微信，听到声音再回来。

- 平台：macOS 13 及以上（在 macOS 26.5 上开发、实测）
- 形态：菜单栏常驻（无 Dock 图标、无窗口）
- 权限：**不需要**辅助功能、屏幕录制等任何系统权限，只读本地会话记录
- 依赖：无第三方依赖；构建只需系统自带 `swiftc`

## 特性

- **两个应用 × 两种时刻**：ChatGPT / WorkBuddy 的「完成」与「需要确认」分别响，互不混淆
- **30 个原创 1 秒音效**：全部由程序合成（44.1kHz 立体声 WAV），附离线试听页
- **四个槽位随便换**：每个应用的「完成 / 需要确认」都能单独从 30 个里挑，点选即试听、立即生效
- **默认配置**：ChatGPT 用 **28 柔和和弦铺底**，WorkBuddy 用 **09 木块双响**
- **菜单里一键测试**、查看事件日志、静音开关、开机自动启动
- 不修改、不注入 ChatGPT / WorkBuddy，应用升级也不受影响（除非官方改了会话文件结构）

## 快速开始

### 方式一：下载现成的 App（推荐）

1. 打开 [Releases](https://github.com/Phil520/ai-sound-alert/releases/latest)，下载 `ai-sound-alert-v1.0.0.zip`（也可以直接下载仓库里的 [`dist/AI提示音-v1.0.0.zip`](dist/AI提示音-v1.0.0.zip)）
2. 解压得到 `AI 提示音.app`，拖到「应用程序」文件夹
3. 首次打开：右键点 App → 打开（应用是 ad-hoc 签名、未经 Apple 公证，直接双击会被 Gatekeeper 拦一次）；或终端执行：
   ```bash
   xattr -dr com.apple.quarantine "/Applications/AI 提示音.app"
   open "/Applications/AI 提示音.app"
   ```
4. 右上角菜单栏出现「一条竖线 + 三道声波」图标即启动成功。**如果没看到图标，看下文《macOS 26：菜单栏看不到图标怎么办》**

### 方式二：从源码构建

需要 Xcode 命令行工具（`xcode-select --install`）。

```bash
git clone https://github.com/Phil520/ai-sound-alert.git
cd ai-sound-alert
./build.sh      # 编译 arm64 + x86_64 通用二进制，生成图标，打包 dist/AI 提示音.app
./install.sh    # 安装到 /Applications，写入登录自启，并启动
```

`build.sh` 产物：`dist/AI 提示音.app`（通用二进制，Intel / Apple Silicon 均可）。
`install.sh` 会：复制到 `/Applications`、写入 `~/Library/LaunchAgents/com.bean.aisoundalert.plist`（登录自启）、启动应用。

## 默认音效

| 应用 | 完成时 | 需要确认时 |
|---|---|---|
| ChatGPT | 28 · 柔和和弦铺底 | 28 · 柔和和弦铺底 |
| WorkBuddy | 09 · 木块双响 | 09 · 木块双响 |

30 个音效全表见 [`sounds/manifest.json`](sounds/manifest.json)，或直接打开试听页：

- 仓库内 [`audition.html`](audition.html)：下载后用浏览器打开，点卡片试听，可「连播全部」、按「完成 / 需确认 / 通用」筛选
- 也可以从应用菜单「完整音效试听页…」打开（App 内置了同一份页面）

### 怎么换音效

点菜单栏图标 →

- `ChatGPT` 下「完成时 / 需要确认时」、`WorkBuddy` 下「完成时 / 需要确认时」四行，各带一个子菜单，列出全部 30 条音效（`编号 · 名称 · 标签`）
- 点哪条就**设为该槽位并立即播放试听**；当前使用的打钩
- 每行第一项「恢复默认（28 / 09）」一键还原
- 菜单里的「测试播放」可以单独试听任意槽位的当前音效

设置保存在 `UserDefaults`（域 `com.bean.aisoundalert`），重启、更新后保留。

## 它是怎么知道你「跑完了 / 需要确认」的

不碰两个应用的界面和网络，只增量监听它们写在本地的会话记录（`~/.workbuddy/projects/**/*.jsonl` 与 `~/.codex/sessions/**/*.jsonl`）。应用启动时先记下已有文件大小，**不追溯历史**；之后每 0.45 秒检查新增内容：

| 应用 | 事件 | 识别的记录 | 说明 |
|---|---|---|---|
| WorkBuddy | 完成 | 新增 `type = acp-terminal-state`，`stopReason = end_turn`（或 `error`） | 一轮回答/任务结束；`cancelled`（你自己点了停止）不响 |
| WorkBuddy | 需要确认 | 新增 `type = function_call`，工具名含 `AskUserQuestion` 或 `ExitPlanMode` | AI 向你提问、或提交计划等你确认 |
| ChatGPT（Codex 桌面端） | 完成 | 新增 `event_msg` 且 `payload.type = task_complete` | 一轮任务结束；`turn_aborted` 不响 |
| ChatGPT（Codex 桌面端） | 需要确认 | 新增 `custom_tool_call` / `function_call`，工具名含 `request_user_input` | AI 请求你输入/确认 |

防抖：同一应用同一种事件 0.9 秒内只响一次；普通工具调用不会触发。

### 实测情况与已知限制（如实说明）

- ✅ **WorkBuddy 完成**：真实使用中已触发（日志可见）。
- ✅ **WorkBuddy 需要确认**：真实弹窗场景已触发并确认出声。
- ⚠️ **ChatGPT 完成 / 需要确认**：规则按 Codex 桌面端（`ChatGPT.app`，bundle id `com.openai.codex`）的会话记录格式编写，合成事件校验通过；但真实会话样本还不够多，**请实际用一次确认**。
- ⚠️ **未覆盖**：WorkBuddy 的「权限审批弹窗」（如执行命令前的允许/拒绝）、ChatGPT 普通对话模式（如果不写上述会话文件）目前可能不响。
- 如果你发现某种情况没响，打开菜单「查看事件日志」对照，或提 Issue 附上当时的场景，我再补规则。

## 菜单栏功能

| 菜单项 | 作用 |
|---|---|
| 状态行 | 是否在监听 / 已静音、今日已响次数、最近一次事件 |
| 启用提示音 | 总开关（关掉后只记日志、不出声） |
| ChatGPT / WorkBuddy → 完成时、需要确认时 | 选择音效（30 条）、恢复默认 |
| 测试播放 | 逐个试听四个槽位当前音效 |
| 完整音效试听页… | 打开内置的 30 音效试听页 |
| 查看事件日志 | 打开 `~/Library/Application Support/AISoundAlert/events.log` |
| 开机自动启动 | 写入 / 删除 `~/Library/LaunchAgents/com.bean.aisoundalert.plist` |
| 退出 AI 提示音 | 退出 |

事件日志每行格式：

```
2026-12-18 21:01:02  [WorkBuddy] 需要确认（正在等你回答问题）→ 播放 09 木块双响
2026-12-18 20:52:56  [WorkBuddy] 完成（回合结束）→ 播放 09 木块双响
```

## macOS 26：菜单栏看不到图标怎么办

macOS 26（Tahoe）起，第三方菜单栏图标改由系统「控制中心」托管，并且**归到「启动这个 App 的进程」名下**：

- 如果 App 是由终端、脚本、AI 代理工具（如 WorkBuddy 的 shell）拉起的，图标会被归到那个工具名下；一旦它未开启「允许在菜单栏显示」，图标就会被系统塞到屏幕边缘或时钟下方——应用进程、声音全部正常，只是图标不画出来。
- 这是系统行为，不是应用坏了。

**解决办法（任选其一）：**

1. **在访达里双击一次 `/Applications/AI 提示音.app`**（或从启动台/程序坞点开）——归属到它自己，图标正常出现；
2. **注销并重新登录**（或重启）——`install.sh` 已写好登录自启，之后由系统 `launchd` 直接拉起，归属正确，不再依赖手动打开；
3. 到「系统设置 → 菜单栏」里找到「AI 提示音」/「WorkBuddy」，把对应开关打开。

## 常见问题

**发消息后没声音？**
1. 先看菜单栏图标是否在、是否误点了「启用提示音」被静音；
2. 打开事件日志看有没有新行：有行但没声 → 检查系统音量 / 输出设备；没行 → 该场景还没被识别（见上文限制），欢迎反馈；
3. 确认你用的是 **ChatGPT 桌面端**或 **WorkBuddy 桌面端**，并且会话记录位置没有被改过。

**会响错吗 / 会重复响吗？**
- 只在新记录出现时响；启动时不追溯历史。同源同类型 0.9 秒内去重。你自己取消/中断的回合不响。

**安装它会不会改 ChatGPT / WorkBuddy 的东西？**
- 不会。它只读取两个应用自己写的本地 JSONL 会话文件，不修改、不发送任何内容，也不联网。

**怎么卸载？**
```bash
launchctl bootout gui/$(id -u)/com.bean.aisoundalert 2>/dev/null || true
rm -f ~/Library/LaunchAgents/com.bean.aisoundalert.plist
rm -rf "/Applications/AI 提示音.app"
rm -rf ~/Library/Application\ Support/AISoundAlert
defaults delete com.bean.aisoundalert 2>/dev/null || true
```

**怎么关掉开机自启？**
- 菜单里取消「开机自动启动」；或删掉上面的 `~/Library/LaunchAgents/com.bean.aisoundalert.plist`。

**音效想调（更长、更亮、更响）？**
- 改 `tools/gen_sounds.py` 里对应编号的函数，运行 `python3 tools/gen_sounds.py` 重新合成；`python3 tools/build_page.py` 重建试听页；然后 `./build.sh && ./install.sh`。需要 Python 3 + numpy。

## 目录结构

```
ai-sound-alert/
├── Sources/                    Swift 源码（AppKit，无第三方依赖）
│   ├── main.swift              单实例锁 + 启动
│   ├── AppDelegate.swift       菜单栏图标、菜单构建与动作
│   ├── AlertEngine.swift       JSONL 追加监听 + 事件识别（WorkBuddy / Codex）
│   ├── SoundLibrary.swift      读取 manifest 与 wav、播放
│   ├── Settings.swift          四个槽位与默认值
│   ├── IconFactory.swift       菜单栏 18pt 模板图标（竖线 + 细波纹）
│   └── LoginItem.swift         登录自启（LaunchAgent）
├── tools/
│   ├── gen_sounds.py           合成 30 个 1 秒音效（numpy，无外部素材）
│   ├── build_page.py           生成内嵌音频的 audition.html
│   └── make_icon.swift         生成 AppIcon.iconset / AppIcon.icns
├── sounds/                     01_s01.wav … 30_s30.wav + manifest.json
├── docs/icon.png               图标预览
├── AppIcon.icns                应用图标
├── audition.html               30 音效试听页（已入库，可直接打开）
├── dist/
│   ├── AI 提示音.app            通用二进制应用（构建产物）
│   └── AI提示音-v1.0.0.zip      打包好的发布包（已入库，也挂在 Release 上）
├── Info.plist / build.sh / install.sh
└── README.md / LICENSE (MIT) / .gitignore
```

## 开发说明

- 环境：macOS 13+、Xcode 命令行工具（`swiftc`、`lipo`、`iconutil`、`codesign`）；Python 3 + numpy 仅重新生成音效/试听页时需要
- 构建：`./build.sh` 会用 `swiftc -target arm64-apple-macos13.0` 与 `x86_64-apple-macos13.0` 各编译一次再 `lipo` 合并为通用二进制，并重新生成 `AppIcon.icns`
- 图标生成：`tools/make_icon.swift` 用 CoreGraphics 画圆角底 + 竖线 + 三道弧，输出 10 个尺寸的 iconset，`iconutil` 转 `.icns`
- 事件规则都在 `Sources/AlertEngine.swift` 的 `handleWorkBuddy` / `handleCodex` 两个函数里，加规则只改这里

## 许可

[MIT](LICENSE) © 2026 huihui
