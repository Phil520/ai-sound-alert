#!/bin/bash
# 编译并打包成 .app（通用二进制：arm64 + x86_64）
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

APP_NAME="AI 提示音"
EXEC_NAME="AISoundAlert"
BUILD_DIR="$DIR/build"
DIST_DIR="$DIR/dist"
APP="$DIST_DIR/$APP_NAME.app"

echo "==> 编译 Swift 源码（arm64 + x86_64）"
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

for arch in arm64 x86_64; do
  swiftc -O \
    -swift-version 5 \
    -target "${arch}-apple-macos13.0" \
    -o "$BUILD_DIR/$EXEC_NAME-$arch" \
    Sources/*.swift
done

echo "==> 合并为通用二进制"
lipo -create \
  "$BUILD_DIR/$EXEC_NAME-arm64" \
  "$BUILD_DIR/$EXEC_NAME-x86_64" \
  -output "$BUILD_DIR/$EXEC_NAME"
chmod +x "$BUILD_DIR/$EXEC_NAME"

echo "==> 生成 App 图标（声波涟漪）"
swiftc -O -swift-version 5 -target "arm64-apple-macos13.0" \
  -o "$BUILD_DIR/make_icon" tools/make_icon.swift
"$BUILD_DIR/make_icon" "$BUILD_DIR"
iconutil -c icns "$BUILD_DIR/AppIcon.iconset" -o "$DIR/AppIcon.icns"

echo "==> 打包 .app"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/sounds"
cp "$BUILD_DIR/$EXEC_NAME" "$APP/Contents/MacOS/$EXEC_NAME"
cp "$DIR/Info.plist" "$APP/Contents/Info.plist"
cp "$DIR/AppIcon.icns" "$APP/Contents/Resources/AppIcon.icns"
cp "$DIR/sounds/"*.wav "$APP/Contents/Resources/sounds/"
cp "$DIR/sounds/manifest.json" "$APP/Contents/Resources/manifest.json"
if [ -f "$DIR/audition.html" ]; then
  cp "$DIR/audition.html" "$APP/Contents/Resources/audition.html"
fi
chmod +x "$APP/Contents/MacOS/$EXEC_NAME"

echo "==> ad-hoc 签名"
codesign --force --sign - "$APP" >/dev/null 2>&1 || echo "    (签名跳过，不影响本机运行)"

echo "==> 完成：$APP"
