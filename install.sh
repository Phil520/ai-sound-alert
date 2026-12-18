#!/bin/bash
# 安装到 /Applications、配置登录自启并启动
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
APP_NAME="AI 提示音"
SRC="$DIR/dist/$APP_NAME.app"
DST="/Applications/$APP_NAME.app"
AGENT="$HOME/Library/LaunchAgents/com.bean.aisoundalert.plist"

if [ ! -d "$SRC" ]; then
  echo "未找到 $SRC，请先运行 ./build.sh"
  exit 1
fi

# 先退出正在运行的旧实例
pkill -f "$DST/Contents/MacOS/AISoundAlert" 2>/dev/null || true
sleep 1

rm -rf "$DST"
cp -R "$SRC" "$DST"
xattr -dr com.apple.quarantine "$DST" 2>/dev/null || true

# 登录自启（LaunchAgent）。macOS 26 起，菜单栏图标归属于启动它的进程，
# 由登录项拉起可以避免被归到别的应用名下而不可见。
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$AGENT" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.bean.aisoundalert</string>
    <key>ProgramArguments</key>
    <array>
        <string>$DST/Contents/MacOS/AISoundAlert</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>ProcessType</key>
    <string>Interactive</string>
    <key>LimitLoadToSessionType</key>
    <string>Aqua</string>
</dict>
</plist>
EOF

echo "已安装到 $DST"
echo "已写入登录自启：$AGENT"
open "$DST"
echo "已启动，请看屏幕右上角菜单栏"
