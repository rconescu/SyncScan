import AppKit
let output = URL(fileURLWithPath: CommandLine.arguments[1])
let source = URL(fileURLWithPath: CommandLine.arguments[2])
let simulator = CommandLine.arguments.count > 3 && CommandLine.arguments[3] == "simulator"
guard let truck = NSImage(contentsOf: source) else { fatalError("Original truck vector could not be rendered") }
let image = NSImage(size: NSSize(width: 1024, height: 1024))
image.lockFocus()
let rect = NSRect(x: 30, y: 30, width: 964, height: 964)
let path = NSBezierPath(roundedRect: rect, xRadius: 210, yRadius: 210)
NSGradient(starting: NSColor(red: 0.04, green: 0.16, blue: 0.25, alpha: 1), ending: simulator ? NSColor(red: 0.24, green: 0.32, blue: 0.62, alpha: 1) : NSColor(red: 0.02, green: 0.51, blue: 0.50, alpha: 1))!.draw(in: path, angle: 40)
truck.draw(in: NSRect(x: 122, y: 242, width: 780, height: 700), from: .zero, operation: .sourceOver, fraction: 1)
let paragraph = NSMutableParagraphStyle(); paragraph.alignment = .center
let text = "SYNCSCAN" as NSString
text.draw(in: NSRect(x: 90, y: 138, width: 844, height: 110), withAttributes: [.font: NSFont.systemFont(ofSize: 76, weight: .semibold), .foregroundColor: NSColor.white, .paragraphStyle: paragraph, .kern: 7])
image.unlockFocus()
let brand = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 512, pixelsHigh: 512, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: brand)
truck.draw(in: NSRect(x: 0, y: 0, width: 512, height: 512))
NSGraphicsContext.restoreGraphicsState()
try brand.representation(using: .png, properties: [:])!.write(to: output.deletingLastPathComponent().appendingPathComponent("TruckMark.png"))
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
