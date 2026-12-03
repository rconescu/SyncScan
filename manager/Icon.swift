import AppKit
let output = URL(fileURLWithPath: CommandLine.arguments[1])
let image = NSImage(size: NSSize(width: 1024, height: 1024))
image.lockFocus()
let rect = NSRect(x: 30, y: 30, width: 964, height: 964)
let path = NSBezierPath(roundedRect: rect, xRadius: 210, yRadius: 210)
NSGradient(starting: NSColor(red: 0.04, green: 0.22, blue: 0.32, alpha: 1), ending: NSColor(red: 0.05, green: 0.57, blue: 0.55, alpha: 1))!.draw(in: path, angle: 40)
let symbol = NSImage(systemSymbolName: "car.side.fill", accessibilityDescription: nil)!.withSymbolConfiguration(.init(pointSize: 410, weight: .regular))!.withSymbolConfiguration(.init(paletteColors: [.white]))!
NSColor.white.set()
symbol.draw(in: NSRect(x: 170, y: 310, width: 684, height: 420), from: .zero, operation: .sourceOver, fraction: 1)
let paragraph = NSMutableParagraphStyle(); paragraph.alignment = .center
let text = "SYNCSCAN" as NSString
text.draw(in: NSRect(x: 90, y: 195, width: 844, height: 110), withAttributes: [.font: NSFont.systemFont(ofSize: 76, weight: .semibold), .foregroundColor: NSColor.white, .paragraphStyle: paragraph, .kern: 7])
image.unlockFocus()
let iconset = output.deletingLastPathComponent().appendingPathComponent("ManagerIcon.iconset")
try FileManager.default.createDirectory(at: iconset, withIntermediateDirectories: true)
for size in [16, 32, 128, 256, 512] {
    for scale in [1, 2] {
        let pixels = size * scale
        let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: pixels, pixelsHigh: pixels, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
        image.draw(in: NSRect(x: 0, y: 0, width: pixels, height: pixels))
        NSGraphicsContext.restoreGraphicsState()
        let name = "icon_\(size)x\(size)\(scale == 2 ? "@2x" : "").png"
        try bitmap.representation(using: .png, properties: [:])!.write(to: iconset.appendingPathComponent(name))
    }
}
let task = Process(); task.executableURL = URL(fileURLWithPath: "/usr/bin/iconutil"); task.arguments = ["-c", "icns", iconset.path, "-o", output.path]; try task.run(); task.waitUntilExit()
guard task.terminationStatus == 0 else { fatalError("Icon generation failed") }
try FileManager.default.removeItem(at: iconset)
