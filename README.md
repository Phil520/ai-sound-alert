# AI 提示音

<img src="https://raw.githubusercontent.com/Phil520/ai-sound-alert/main/docs/icon.png" width="120" alt="icon">

macOS 菜单栏小工具：ChatGPT 与 WorkBuddy 跑完、或需要你确认时，播一个 1 秒音效。

## 默认音效

| 来源 | 完成时 | 需要确认时 |
|---|---|---|
| ChatGPT | 28 · 柔和和弦铺底 | 28 · 柔和和弦铺底 |
| WorkBuddy | 09 · 木块双响 | 09 · 木块双响 |

点菜单栏图标 → 每个应用下「完成时 / 需要确认时」都能单独从 30 个音效里改（选中即试听）；「测试播放」可分别试听当前配置；「完整音效试听页」打开 30 个音效的网页试听。合计可配置 4 个槽位。

## 识别方式

不修改、不注入两个应用，只读它们的本地会话记录（文件追加监听，0.45 秒轮询）：

- **WorkBuddy**：`~/.workbuddy/projects/**/*.jsonl`
  - 新增 `acp-terminal-state` 且 `stopReason = end_turn` / `error` → 完成
  - 新增 `function_call`，工具名为 `AskUserQuestion` → 需要确认（正在等你回答问题）
- **ChatGPT（Codex 桌面端）**：`~/.codex/sessions/**/*.jsonl`
  - 新增 `event_msg` / `task_complete` → 完成
  - 新增 `custom_tool_call` / `function_call`，工具名含 `request_user_input` → 需要确认（正在等你输入）

不触发的情况：用户自己中断（`cancelled` / `turn_aborted`）、普通工具调用、历史记录补写。

已知限制：
- WorkBuddy 的「权限审批弹窗」（例如执行命令前的允许/拒绝）目前没有对应会话记录，暂不会被识别为「需要确认」；如需要，把弹窗样式/触发方式反馈后可以补。
- ChatGPT 的普通对话（非 Codex 代理模式）是否落同样的 rollout 文件取决于其版本；若发普通消息跑完不响，同样反馈后补规则。

## 安装与使用

```bash
./build.sh        # 编译 arm64 + x86_64 通用二进制，生成声波涟漪图标，打包 dist/AI 提示音.app
./install.sh      # 安装到 /Applications，写入登录自启（~/Library/LaunchAgents/com.bean.aisoundalert.plist），启动
```

依赖：macOS 13+、Xcode 命令行工具（`swiftc` / `iconutil`）；重新生成音效或试听页另需 Python 3 + numpy。`audition.html` 是生成物，运行 `python3 tools/build_page.py` 可重建。

- 安装位置：`/Applications/AI 提示音.app`
- 菜单栏操作：启用/静音、四个槽位选音效、测试播放、试听页、查看事件日志、开机自动启动、退出
- 事件日志：`~/Library/Application Support/AISoundAlert/events.log`
- 设置存于 `UserDefaults` 域 `com.bean.aisoundalert`

### macOS 26 菜单栏图标不可见说明

macOS 26 起，第三方菜单栏图标由控制中心托管，并归到「启动它的进程」名下；如果 App 是由终端/代理工具拉起，就归到该工具名下，若它未开启「允许在菜单栏显示」，图标会被塞到边缘或时钟下方而不可见（进程、功能都正常）。
处理办法：在访达里双击 `/Applications/AI 提示音.app` 启动，或注销重新登录（登录自启由 launchd 拉起，归属自身）。

## 目录结构

```
ai-sound-alert/
├── Sources/               Swift 源码（AppKit，无第三方依赖）
│   ├── main.swift         单实例锁 + 启动
│   ├── AppDelegate.swift  菜单栏项与菜单
│   ├── AlertEngine.swift  会话文件监听 + 事件识别
│   ├── SoundLibrary.swift 音效清单与播放
│   ├── Settings.swift     槽位与默认音效
│   ├── IconFactory.swift  菜单栏模板图标（一线 + 细波纹）
│   └── LoginItem.swift    登录自启（LaunchAgent）
├── tools/
│   ├── gen_sounds.py      numpy 合成 30 个 1 秒音效
│   ├── build_page.py      生成内嵌音频的 audition.html
│   └── make_icon.swift    生成 AppIcon.icns 图标
├── sounds/                30 个 wav + manifest.json（已入库）
├── docs/icon.png          图标预览
├── AppIcon.icns           应用图标
├── audition.html          30 个音效试听页（生成物，未入库；tools/build_page.py 生成）
├── Info.plist / build.sh / install.sh
└── dist/AI 提示音.app      构建产物（未入库）
```

## 实测情况

- WorkBuddy 完成（`acp-terminal-state / end_turn`）与需要确认（`AskUserQuestion`）：均已实际触发并出声。
- ChatGPT 完成 / 需要确认：按 Codex 桌面端 rollout 规则实现，合成事件校验通过；真实会话待更多使用验证。

