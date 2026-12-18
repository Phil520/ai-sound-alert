import AppKit
import CoreGraphics

enum IconFactory {
    /// 菜单栏 18pt 模板图标（@2x 位图）：一条竖线 + 两道细声波弧线
    static func menuBarIcon() -> NSImage {
        let px = 36
        guard let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: px, pixelsHigh: px,
                                         bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                                         isPlanar: false, colorSpaceName: .deviceRGB,
                                         bytesPerRow: 0, bitsPerPixel: 0) else {
            return NSImage(size: NSSize(width: 18, height: 18))
        }
        rep.size = NSSize(width: 18, height: 18)

        NSGraphicsContext.saveGraphicsState()
        if let g = NSGraphicsContext(bitmapImageRep: rep) {
            NSGraphicsContext.current = g
            let ctx = g.cgContext
            ctx.setShouldAntialias(true)
            ctx.setStrokeColor(NSColor.black.cgColor)
            ctx.setLineCap(.round)
            let lw: CGFloat = 1.7

            let baseX: CGFloat = 5.0
            ctx.setLineWidth(lw)
            ctx.move(to: CGPoint(x: baseX, y: 5.0))
            ctx.addLine(to: CGPoint(x: baseX, y: 13.0))
            ctx.strokePath()

            let center = CGPoint(x: baseX, y: 9.0)
            for (r, ang) in [(3.9, 44.0), (6.7, 47.0)] {
                ctx.setLineWidth(lw)
                ctx.addArc(center: center, radius: CGFloat(r),
                           startAngle: -CGFloat(ang) * .pi / 180,
                           endAngle: CGFloat(ang) * .pi / 180, clockwise: false)
                ctx.strokePath()
            }
        }
        NSGraphicsContext.restoreGraphicsState()

        let img = NSImage(size: NSSize(width: 18, height: 18))
        img.addRepresentation(rep)
        img.isTemplate = true
        return img
    }
}
