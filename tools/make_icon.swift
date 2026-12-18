import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

// 生成 AppIcon.icns：深色圆角底 + 一条竖线 + 细线声波涟漪（极简线描）
// 用法：make_icon <输出目录>

func makeContext(_ size: Int) -> CGContext? {
    let cs = CGColorSpaceCreateDeviceRGB()
    return CGContext(data: nil, width: size, height: size, bitsPerComponent: 8,
                     bytesPerRow: 0, space: cs,
                     bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
}

func rgb(_ r: Double, _ g: Double, _ b: Double, _ a: Double = 1) -> CGColor {
    CGColor(red: r, green: g, blue: b, alpha: a)
}

func render(size: Int) -> CGImage? {
    guard let ctx = makeContext(size) else { return nil }
    let W = CGFloat(size)
    let cs = CGColorSpaceCreateDeviceRGB()
    ctx.setShouldAntialias(true)
    ctx.interpolationQuality = .high

    // 背景圆角方块
    let inset = W * 0.045
    let rect = CGRect(x: inset, y: inset, width: W - 2 * inset, height: W - 2 * inset)
    let radius = (W - 2 * inset) * 0.225
    let bgPath = CGPath(roundedRect: rect, cornerWidth: radius, cornerHeight: radius, transform: nil)

    ctx.saveGState()
    ctx.addPath(bgPath)
    ctx.clip()

    // 极克制的深墨蓝渐变
    let bgColors = [rgb(0.098, 0.122, 0.176), rgb(0.039, 0.051, 0.078)] as CFArray
    if let grad = CGGradient(colorsSpace: cs, colors: bgColors, locations: [0, 1]) {
        ctx.drawLinearGradient(grad, start: CGPoint(x: W / 2, y: W - inset),
                               end: CGPoint(x: W / 2, y: inset), options: [])
    }
    ctx.restoreGState()

    // 线描：一条竖线 + 三道细弧
    let lineColor = rgb(1.0, 0.925, 0.80)
    let lw = W * 0.052
    ctx.setStrokeColor(lineColor)
    ctx.setLineWidth(lw)
    ctx.setLineCap(.round)

    let baseX = W * 0.315
    let cy = W * 0.50
    let half: CGFloat = 0.185 * W
    ctx.move(to: CGPoint(x: baseX, y: cy - half))
    ctx.addLine(to: CGPoint(x: baseX, y: cy + half))
    ctx.strokePath()

    let center = CGPoint(x: baseX, y: cy)
    let arcs: [(CGFloat, CGFloat, CGFloat)] = [
        (0.150, -42, 42),
        (0.250, -46, 46),
        (0.350, -50, 50),
    ]
    for (r, a0, a1) in arcs {
        ctx.setLineWidth(lw)
        ctx.setStrokeColor(lineColor)
        ctx.addArc(center: center, radius: r * W,
                   startAngle: a0 * .pi / 180, endAngle: a1 * .pi / 180, clockwise: false)
        ctx.strokePath()
    }

    return ctx.makeImage()
}

func writePNG(_ image: CGImage, to url: URL) -> Bool {
    guard let dest = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil) else { return false }
    CGImageDestinationAddImage(dest, image, nil)
    return CGImageDestinationFinalize(dest)
}

let outDir = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "."
let iconset = URL(fileURLWithPath: outDir).appendingPathComponent("AppIcon.iconset")
try? FileManager.default.removeItem(at: iconset)
try! FileManager.default.createDirectory(at: iconset, withIntermediateDirectories: true)

let specs: [(Int, String)] = [
    (16, "icon_16x16.png"), (32, "icon_16x16@2x.png"),
    (32, "icon_32x32.png"), (64, "icon_32x32@2x.png"),
    (128, "icon_128x128.png"), (256, "icon_128x128@2x.png"),
    (256, "icon_256x256.png"), (512, "icon_256x256@2x.png"),
    (512, "icon_512x512.png"), (1024, "icon_512x512@2x.png"),
]
for (px, name) in specs {
    guard let img = render(size: px) else { print("render failed", px); exit(1) }
    guard writePNG(img, to: iconset.appendingPathComponent(name)) else { print("png failed", name); exit(1) }
}
print("iconset written:", iconset.path)
