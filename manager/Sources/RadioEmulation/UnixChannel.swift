import Foundation
import Darwin

public enum GuestChannelError: Error { case invalid, closed, timedOut, protocolError, commandRejected(String) }
/// Private local sockets only. No TCP, DNS, clipboard, file transfer or host device forwarding.
public final class UnixChannel {
    private var fd: Int32 = -1
    private let lock = NSLock()
    public init(path: String) throws {
        guard path.utf8.count < 104, !path.utf8.contains(0) else { throw GuestChannelError.invalid }
        var info = stat()
        guard lstat(path,&info)==0, info.st_mode & S_IFMT == S_IFSOCK, info.st_uid == getuid() else { throw GuestChannelError.invalid }
        var address = sockaddr_un(); address.sun_family = sa_family_t(AF_UNIX)
        withUnsafeMutableBytes(of:&address.sun_path) { bytes in
            bytes.initializeMemory(as:UInt8.self,repeating:0)
            path.utf8CString.withUnsafeBytes { bytes.copyBytes(from:$0) }
        }
        fd = socket(AF_UNIX,SOCK_STREAM,0)
        guard fd >= 0 else { throw GuestChannelError.closed }
        _ = fcntl(fd,F_SETFD,FD_CLOEXEC)
        var one: Int32 = 1;setsockopt(fd,SOL_SOCKET,SO_NOSIGPIPE,&one,socklen_t(MemoryLayout.size(ofValue:one)))
        let result = withUnsafePointer(to:&address) { p in p.withMemoryRebound(to:sockaddr.self,capacity:1) { Darwin.connect(fd,$0,socklen_t(MemoryLayout<sockaddr_un>.size)) } }
        guard result == 0 else { close();throw GuestChannelError.closed }
    }
    public func close() { lock.lock();let old=fd;fd = -1;lock.unlock();if old >= 0 { shutdown(old,SHUT_RDWR);Darwin.close(old) } }
    deinit { close() }
    public func read(_ count:Int, timeout:Int32 = 10000) throws -> Data {
        guard count >= 0, count <= 16*1024*1024 else { throw GuestChannelError.invalid }
        let owned:Int32 = try { lock.lock();defer{lock.unlock()};guard fd>=0 else{throw GuestChannelError.closed};return fcntl(fd,F_DUPFD_CLOEXEC,0) }()
        guard owned>=0 else{throw GuestChannelError.closed};defer{Darwin.close(owned)}
        var bytes = Data(count:count);var offset=0
        let deadline = ProcessInfo.processInfo.systemUptime+Double(timeout)/1000
        while offset<count {
            let socket=owned;let remaining=Int32(min(Double(Int32.max),max(0,(deadline-ProcessInfo.processInfo.systemUptime)*1000)))
            guard remaining > 0 else { throw GuestChannelError.timedOut }
            var item=pollfd(fd:socket,events:Int16(POLLIN),revents:0)
            let ready=poll(&item,1,remaining)
            if ready < 0 && errno == EINTR { continue }
            guard ready > 0 else { throw GuestChannelError.timedOut }
            let n=bytes.withUnsafeMutableBytes { Darwin.read(socket,$0.baseAddress!.advanced(by:offset),count-offset) }
            guard n>0 else { throw GuestChannelError.closed };offset+=n
        };return bytes
    }
    public func write(_ bytes:Data) throws {
        guard bytes.count <= 1024*1024 else { throw GuestChannelError.invalid }
        lock.lock();defer{lock.unlock()};guard fd >= 0 else { throw GuestChannelError.closed }
        var offset=0
        while offset<bytes.count {
            var item=pollfd(fd:fd,events:Int16(POLLOUT),revents:0)
            guard poll(&item,1,2000)>0 else { throw GuestChannelError.timedOut }
            let n=bytes.withUnsafeBytes { Darwin.write(fd,$0.baseAddress!.advanced(by:offset),bytes.count-offset) }
            guard n>0 else { throw GuestChannelError.closed };offset+=n
        }
    }
    public func line(timeout:Int32=10000) throws -> Data {
        var out=Data();let deadline=ProcessInfo.processInfo.systemUptime+Double(timeout)/1000
        while out.count<65536 { let remaining=Int32(min(Double(Int32.max),max(0,(deadline-ProcessInfo.processInfo.systemUptime)*1000)));guard remaining>0 else{throw GuestChannelError.timedOut};let b=try read(1,timeout:remaining);if b[0]==10{return out};out.append(b) }
        throw GuestChannelError.invalid
    }
}
