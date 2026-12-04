import XCTest
import Foundation
import Darwin
@testable import RadioEmulation
final class FramebufferTests:XCTestCase {
    private func fixture(_ reply:Data,_ body:(GuestFramebuffer)throws->Void)throws {
        let root=URL(fileURLWithPath:"/private/tmp/srf-"+UUID().uuidString)
        try FileManager.default.createDirectory(at:root,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
        defer{try? FileManager.default.removeItem(at:root)}
        let path=root.appendingPathComponent("guest.sock").path
        let server=socket(AF_UNIX,SOCK_STREAM,0);defer{Darwin.close(server)}
        var address=sockaddr_un();address.sun_family=sa_family_t(AF_UNIX)
        withUnsafeMutableBytes(of:&address.sun_path){buffer in path.utf8CString.withUnsafeBytes{buffer.copyBytes(from:$0)}}
        let bound=withUnsafePointer(to:&address){$0.withMemoryRebound(to:sockaddr.self,capacity:1){Darwin.bind(server,$0,socklen_t(MemoryLayout<sockaddr_un>.size))}}
        XCTAssertEqual(bound,0);XCTAssertEqual(listen(server,1),0)
        let done=DispatchSemaphore(value:0)
        DispatchQueue.global().async{
            let fd=accept(server,nil,nil);defer{if fd>=0{Darwin.close(fd)};done.signal()}
            guard fd>=0 else{return};var one:Int32=1;setsockopt(fd,SOL_SOCKET,SO_NOSIGPIPE,&one,socklen_t(4))
            _ = reply.withUnsafeBytes{Darwin.write(fd,$0.baseAddress,reply.count)}
            var byte=[UInt8](repeating:0,count:1024),item=pollfd(fd:fd,events:Int16(POLLIN),revents:0)
            for _ in 0..<20 {if poll(&item,1,100)<=0{continue};if Darwin.read(fd,&byte,byte.count)<=0{break}}
        }
        let client=try GuestFramebuffer(path:path)
        defer{client.close();XCTAssertEqual(done.wait(timeout:.now()+3),.success)}
        try body(client)
    }
    private func greeting(width:UInt16=2,height:UInt16=1,name:UInt32=0)->Data {
        var b=Data("RFB 003.008\n".utf8);b.append(contentsOf:[1,1,0,0,0,0])
        b.append(contentsOf:[UInt8(width>>8),UInt8(width&255),UInt8(height>>8),UInt8(height&255)])
        b.append(Data(repeating:0,count:16));b.append(contentsOf:[UInt8(name>>24),UInt8((name>>16)&255),UInt8((name>>8)&255),UInt8(name&255)]);return b
    }
    func testActualProtocolDecoderPreservesGuestBytes()throws {
        var bytes=greeting();bytes.append(contentsOf:[0,0,0,1,0,0,0,0,0,2,0,1,0,0,0,0,10,20,30,0,40,50,60,0])
        try fixture(bytes){client in try client.handshake();let frame=try XCTUnwrap(client.next());XCTAssertEqual(frame.width,2);XCTAssertEqual(frame.height,1);XCTAssertEqual(frame.bytes,Data([10,20,30,0,40,50,60,0]));XCTAssertNotNil(frame.image());try client.touch(x:1,y:0,down:true);XCTAssertThrowsError(try client.touch(x:2,y:0,down:false))}
    }
    func testMalformedGuestDimensionsNamesAndRectanglesFailClosed()throws {
        for bytes in [greeting(width:65535),greeting(width:0),greeting(name:4097)] {
            try fixture(bytes){client in XCTAssertThrowsError(try client.handshake())}
        }
        var bad=greeting();bad.append(contentsOf:[0,0,0,1,0,2,0,0,0,2,0,1,0,0,0,0])
        try fixture(bad){client in try client.handshake();XCTAssertThrowsError(try client.next())}
    }
}
