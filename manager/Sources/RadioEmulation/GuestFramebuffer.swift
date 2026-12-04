import Foundation
import CoreGraphics

public struct GuestPixels {
    public let width:Int, height:Int, bytes:Data
    public func image() -> CGImage? {
        guard let provider=CGDataProvider(data:bytes as CFData) else { return nil }
        return CGImage(width:width,height:height,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:width*4,
                       space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.noneSkipFirst.rawValue).union(.byteOrder32Little),provider:provider,decode:nil,shouldInterpolate:false,intent:.defaultIntent)
    }
}
/// RFB 3.8 raw guest output. Bounded rectangles, resize, names and pixel storage.
/// A framebuffer is display evidence only, never proof of QNX or factory boot.
public final class GuestFramebuffer {
    private let channel:UnixChannel
    private(set) public var width=0, height=0
    private var pixels=Data()
    public init(path:String) throws { channel=try UnixChannel(path:path) }
    public func close() { channel.close() }
    private func u16(_ b:Data,_ at:Int=0)->Int { Int(b[at])*256+Int(b[at+1]) }
    private func u32(_ b:Data,_ at:Int=0)->UInt32 { b[at..<at+4].reduce(UInt32(0)){($0<<8)|UInt32($1)} }
    public static func validSize(_ w:Int,_ h:Int)->Bool { w>0 && h>0 && w<=1920 && h<=1200 }
    private func resize(_ w:Int,_ h:Int)throws {
        guard Self.validSize(w,h) else { throw GuestChannelError.invalid };width=w;height=h;pixels=Data(count:w*h*4)
    }
    public func handshake() throws {
        guard try channel.read(12)==Data("RFB 003.008\n".utf8) else { throw GuestChannelError.protocolError }
        try channel.write(Data("RFB 003.008\n".utf8))
        let n=Int(try channel.read(1)[0]);guard n>0,n<=32 else{throw GuestChannelError.protocolError}
        guard try channel.read(n).contains(1) else{throw GuestChannelError.protocolError}
        try channel.write(Data([1]));guard try u32(channel.read(4))==0 else{throw GuestChannelError.protocolError}
        try channel.write(Data([1]))
        let initData=try channel.read(24);try resize(u16(initData),u16(initData,2))
        let name=Int(u32(initData,20));guard name<=4096 else{throw GuestChannelError.invalid};_ = try channel.read(name)
        // 32-bit, little-endian truecolour; bytes B,G,R,unused.
        try channel.write(Data([0,0,0,0,32,24,0,1,0,255,0,255,0,255,16,8,0,0,0,0]))
        try channel.write(Data([2,0,0,2,0,0,0,0,255,255,255,33])) // Raw, DesktopSize(-223)
        try request(incremental:false)
    }
    public func request(incremental:Bool=true)throws {
        try channel.write(Data([3,incremental ? 1:0,0,0,0,0,UInt8(width>>8),UInt8(width&255),UInt8(height>>8),UInt8(height&255)]))
    }
    public func next() throws -> GuestPixels? {
        let type=try channel.read(1,timeout:Int32.max)[0]
        if type==2 { return nil } // bell, no host sound
        guard type==0 else{throw GuestChannelError.protocolError}
        let h=try channel.read(3);let count=u16(h,1);guard count<=4096 else{throw GuestChannelError.invalid}
        var changed=false;var budget=0
        for _ in 0..<count {
            let r=try channel.read(12);let x=u16(r),y=u16(r,2),w=u16(r,4),h=u16(r,6),encoding=Int32(bitPattern:u32(r,8))
            if encoding == -223 { try resize(w,h);continue }
            guard encoding==0,w>0,h>0,x+w<=width,y+h<=height else{throw GuestChannelError.invalid}
            budget+=w*h*4;guard budget<=16*1024*1024 else{throw GuestChannelError.invalid}
            let bytes=try channel.read(w*h*4)
            for line in 0..<h { pixels.replaceSubrange(((y+line)*width+x)*4..<((y+line)*width+x+w)*4,with:bytes[line*w*4..<(line+1)*w*4]) }
            changed=true
        }
        try request()
        return changed ? GuestPixels(width:width,height:height,bytes:pixels):nil
    }
    public func touch(x:UInt16,y:UInt16,down:Bool)throws {
        guard Int(x)<width,Int(y)<height else{throw GuestChannelError.invalid}
        try channel.write(Data([5,down ? 1:0,UInt8(x>>8),UInt8(x&255),UInt8(y>>8),UInt8(y&255)]))
    }
}
