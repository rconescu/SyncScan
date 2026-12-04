import AppKit

/// Only externally delivered guest pixels may populate this surface.
/// Missing output stays black. No fixture image, generated screen or web content.
public final class GuestDisplay: NSView {
    public var image: CGImage? { didSet { needsDisplay = true } }
    public var pointer: ((UInt16, UInt16, Bool) -> Void)?
    private var pressed:(UInt16,UInt16)?
    public override var isFlipped: Bool { true }
    public override var acceptsFirstResponder: Bool { true }
    public static func contentRect(in bounds: NSRect, width: Int = 800, height: Int = 480) -> NSRect {
        guard bounds.width.isFinite, bounds.height.isFinite, bounds.width > 0, bounds.height > 0, width > 0, height > 0, width<=1920, height<=1200 else { return .zero }
        let scale = min(bounds.width / CGFloat(width), bounds.height / CGFloat(height))
        let size = NSSize(width:CGFloat(width)*scale, height:CGFloat(height)*scale)
        return NSRect(x:bounds.midX-size.width/2,y:bounds.midY-size.height/2,width:size.width,height:size.height)
    }
    public static func point(_ point: NSPoint, in bounds: NSRect, width: Int = 800, height: Int = 480) -> (UInt16, UInt16)? {
        let rect = contentRect(in:bounds,width:width,height:height)
        guard point.x.isFinite,point.y.isFinite,rect.width > 0, rect.height > 0, point.x >= rect.minX, point.x < rect.maxX,
              point.y >= rect.minY, point.y < rect.maxY else { return nil }
        return (UInt16(min(width-1,Int((point.x-rect.minX)*CGFloat(width)/rect.width))),
                UInt16(min(height-1,Int((point.y-rect.minY)*CGFloat(height)/rect.height))))
    }
    public override func draw(_ dirtyRect: NSRect) {
        NSColor.black.setFill(); bounds.fill()
        guard let image, let context = NSGraphicsContext.current?.cgContext else { return }
        let rect = Self.contentRect(in:bounds,width:image.width,height:image.height)
        context.saveGState(); context.interpolationQuality = .none
        context.translateBy(x:rect.minX,y:rect.maxY);context.scaleBy(x:1,y:-1)
        context.draw(image,in:CGRect(origin:.zero,size:rect.size));context.restoreGState()
    }
    private func send(_ event: NSEvent, down: Bool) {
        guard let image else{return}
        let p=Self.point(convert(event.locationInWindow,from:nil),in:bounds,width:image.width,height:image.height)
        if down, let p { pressed=p;pointer?(p.0,p.1,true) }
        else if !down,let release=p ?? pressed { pressed=nil;pointer?(release.0,release.1,false) }
    }
    public override func mouseDown(with event: NSEvent) { window?.makeFirstResponder(self); send(event,down:true) }
    public override func mouseDragged(with event: NSEvent) { send(event,down:true) }
    public override func mouseUp(with event: NSEvent) { send(event,down:false) }
}
