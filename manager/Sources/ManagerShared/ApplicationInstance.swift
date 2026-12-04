import Foundation
import Darwin
import AppKit

/// One UI owner per private home. The lock is never inherited by subprocesses.
@MainActor public final class ApplicationInstance {
    private var descriptor: Int32 = -1
    public init(home: URL, name: String) throws {
        try FileManager.default.createDirectory(at: home, withIntermediateDirectories: true)
        let path=home.appendingPathComponent(name+".ui.lock")
        descriptor=Darwin.open(path.path,O_RDWR|O_CREAT|O_NOFOLLOW|O_CLOEXEC,0o600)
        guard descriptor>=0 else { throw ManagerError.message("Cannot establish application ownership.") }
        guard flock(descriptor, LOCK_EX|LOCK_NB)==0 else {
            var data=[UInt8](repeating:0,count:32);let count=read(descriptor,&data,data.count)
            if count>0, let pid=Int32(String(decoding:data.prefix(count),as:UTF8.self).trimmingCharacters(in:.whitespacesAndNewlines)),
               let other=NSRunningApplication(processIdentifier:pid),other.bundleIdentifier==Bundle.main.bundleIdentifier { other.activate() }
            Darwin.close(descriptor);descriptor = -1
            throw ManagerError.message("This application is already running for this profile.")
        }
        let bytes=Array("\(getpid())\n".utf8);ftruncate(descriptor,0);_ = bytes.withUnsafeBytes { write(descriptor,$0.baseAddress,bytes.count) }
    }
    deinit { if descriptor>=0 { Darwin.close(descriptor) } }
}
