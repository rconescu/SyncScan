import Foundation
import Darwin

/// Explicit owned QCOW2 overlay. QEMU's snapshot=on forces no-flush even when
/// writethrough was requested; do not use that mode for durable reference I/O.
/// Only our fixed raw backing name and bounded, unencrypted64MiB profile exist.
enum GuestDiskOverlay {
    static func number(_ bytes:Data,_ offset:Int,_ count:Int)->UInt64 {
        var value:UInt64=0;for i in offset..<offset+count{value=(value<<8)|UInt64(bytes[i])};return value
    }
    static func validate(_ file:URL)throws {
        var info=stat();guard lstat(file.path,&info)==0,info.st_mode&S_IFMT==S_IFREG,info.st_uid==getuid(),info.st_nlink==1,info.st_size>=104,info.st_size<=80*1024*1024 else{throw GuestChannelError.invalid}
        let handle=try FileHandle(forReadingFrom:file);defer{try? handle.close()}
        let bytes=try handle.read(upToCount:4096) ?? Data()
        guard bytes.count>=104,number(bytes,0,4)==0x514649fb,number(bytes,4,4)==3,number(bytes,20,4)==16,number(bytes,24,8)==64*1024*1024,number(bytes,32,4)==0,number(bytes,60,4)==0,number(bytes,72,8)==0,number(bytes,80,8)==0,number(bytes,88,8)==0 else{throw GuestChannelError.invalid}
        let offset=number(bytes,8,8),size=number(bytes,16,4),name=Data("owned-emmc.raw".utf8)
        let header=number(bytes,100,4)
        guard header>=104,header<=4096,size==name.count,offset>=header,offset<=UInt64(bytes.count),size<=UInt64(bytes.count)-offset,bytes.subdata(in:Int(offset)..<Int(offset+size))==name else{throw GuestChannelError.invalid}
    }
    private static func command(_ arguments:[String],root:URL,profile:URL)throws->Data {
        guard let tool=["/opt/local/bin/qemu-img","/opt/homebrew/bin/qemu-img"].first(where:{FileManager.default.isExecutableFile(atPath:$0)}) else{throw GuestChannelError.invalid}
        let child=Process(),pipe=Pipe();child.executableURL=URL(fileURLWithPath:"/usr/bin/sandbox-exec");child.arguments=["-f",profile.path,tool]+arguments;child.currentDirectoryURL=root
        child.environment=["PATH":"/usr/bin:/bin","HOME":root.path,"TMPDIR":root.path];child.standardInput=FileHandle.nullDevice;child.standardOutput=pipe;child.standardError=pipe
        try child.run();try? pipe.fileHandleForWriting.close();let end=Date().addingTimeInterval(5)
        while child.isRunning && Date()<end{Thread.sleep(forTimeInterval:0.01)}
        if child.isRunning{child.terminate();Thread.sleep(forTimeInterval:0.05);if child.isRunning{Darwin.kill(child.processIdentifier,SIGKILL)}}
        child.waitUntilExit();let output=pipe.fileHandleForReading.readDataToEndOfFile();try? pipe.fileHandleForReading.close()
        guard output.count<=8192,child.terminationStatus==0 else{
#if DEBUG
            let detail=String(data:output.prefix(8192),encoding:.utf8) ?? "unreadable"
            fputs("Owned image helper failed: \(child.terminationStatus) \(detail)\n",stderr)
#endif
            throw GuestChannelError.invalid
        };return output
    }
    static func prepare(source:URL,root:URL,profile:URL)throws->URL {
        guard source==root.appendingPathComponent("owned-emmc.raw"),source.standardizedFileURL==source.resolvingSymlinksInPath() else{throw GuestChannelError.invalid}
        var sourceInfo=stat();guard lstat(source.path,&sourceInfo)==0,sourceInfo.st_mode&S_IFMT==S_IFREG,sourceInfo.st_uid==getuid(),sourceInfo.st_nlink==1,sourceInfo.st_size==64*1024*1024 else{throw GuestChannelError.invalid}
        let file=root.appendingPathComponent("owned-emmc.qcow2")
        var info=stat()
        if lstat(file.path,&info) != 0 {
            guard errno==ENOENT,let free=try root.resourceValues(forKeys:[.volumeAvailableCapacityKey]).volumeAvailableCapacity,free>16*1024*1024 else{throw GuestChannelError.invalid}
            _ = try command(["create","-f","qcow2","-F","raw","-b","owned-emmc.raw","-o","compat=1.1,lazy_refcounts=off,cluster_size=65536",file.path],root:root,profile:profile)
        }
        try validate(file) // Before opening it in any third-party image parser.
        let raw=try command(["info","-f","qcow2","--output=json",file.path],root:root,profile:profile)
        guard let data=try JSONSerialization.jsonObject(with:raw) as? [String:Any],data["format"] as? String=="qcow2",data["virtual-size"] as? Int==64*1024*1024,data["backing-filename"] as? String=="owned-emmc.raw",data["backing-filename-format"] as? String=="raw" else{throw GuestChannelError.invalid}
        return file
    }
}
