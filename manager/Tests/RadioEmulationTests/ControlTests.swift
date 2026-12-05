import XCTest
import Foundation
import Darwin
@testable import RadioEmulation
final class ControlTests:XCTestCase {
    func testCPUReadDoesNotExposeArbitraryMonitorCommands() throws {
        let root=URL(fileURLWithPath:"/private/tmp/sqmp-"+UUID().uuidString)
        try FileManager.default.createDirectory(at:root,withIntermediateDirectories:false)
        defer{try? FileManager.default.removeItem(at:root)}
        let server=socket(AF_UNIX,SOCK_STREAM,0);defer{Darwin.close(server)}
        var address=sockaddr_un();address.sun_family=sa_family_t(AF_UNIX)
        let path=root.appendingPathComponent("qmp.sock").path
        withUnsafeMutableBytes(of:&address.sun_path){buf in path.utf8CString.withUnsafeBytes{buf.copyBytes(from:$0)}}
        XCTAssertEqual(withUnsafePointer(to:&address){$0.withMemoryRebound(to:sockaddr.self,capacity:1){Darwin.bind(server,$0,socklen_t(MemoryLayout<sockaddr_un>.size))}},0)
        XCTAssertEqual(listen(server,1),0)
        let done=DispatchSemaphore(value:0)
        DispatchQueue.global().async {
            let fd=accept(server,nil,nil);defer{Darwin.close(fd);done.signal()}
            guard fd>=0 else{return}
            func send(_ data:Data){_ = data.withUnsafeBytes{Darwin.write(fd,$0.baseAddress,data.count)}}
            send(Data("{\"QMP\":{}}\n".utf8))
            for expected in ["qmp_capabilities","human-monitor-command"] {
                var line=Data(),byte:UInt8=0
                while line.count<1024 && Darwin.read(fd,&byte,1)==1 {if byte==10{break};line.append(byte)}
                guard let row=(try? JSONSerialization.jsonObject(with:line)) as? [String:Any],row["execute"] as? String==expected,let id=row["id"] as? String else{return}
                var reply=(try? JSONSerialization.data(withJSONObject:["return":expected=="human-monitor-command" ? "own CPU registers":"", "id":id])) ?? Data();reply.append(10);send(reply)
            }
        }
        let client=try GuestControl(path:path);defer{client.close();XCTAssertEqual(done.wait(timeout:.now()+3),.success)}
        let blocked:[[String:Any]]=[["command-line":"stop"],["command-line":"info registers","extra":true],[:],["command-line":7]]
        for args in blocked {
            XCTAssertThrowsError(try client.command("human-monitor-command",arguments:args))
        }
        XCTAssertEqual(try client.command("human-monitor-command",arguments:["command-line":"info registers"])["return"] as? String,"own CPU registers")
    }
}
