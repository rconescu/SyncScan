import Foundation
import Darwin

/// Volatile main RAM for the internal owned-code renderer. Never a physical
/// disk or reusable image. Cleanup requires the exact file identity we created.
struct GuestRAMImage {
    let url:URL
    private let device:dev_t,inode:ino_t,birthSeconds:Int,birthNanos:Int
    static let bytes:off_t=256*1024*1024
    init(root:URL)throws {
        guard root.standardizedFileURL==root.resolvingSymlinksInPath(),root.path.hasPrefix("/private/tmp/ss-") else{throw GuestChannelError.invalid}
        url=root.appendingPathComponent("owned-graphics-ram.bin")
        let fd=Darwin.open(url.path,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0o600)
        guard fd>=0 else{throw GuestChannelError.invalid}
        defer{_ = Darwin.close(fd)}
        var info=stat()
        guard ftruncate(fd,Self.bytes)==0,fstat(fd,&info)==0,info.st_mode&S_IFMT==S_IFREG,info.st_uid==getuid(),info.st_nlink==1,info.st_mode&0o077==0 else{throw GuestChannelError.invalid}
        device=info.st_dev;inode=info.st_ino;birthSeconds=info.st_birthtimespec.tv_sec;birthNanos=info.st_birthtimespec.tv_nsec
    }
    func cleanup(){
        var info=stat()
        guard lstat(url.path,&info)==0,info.st_mode&S_IFMT==S_IFREG,info.st_uid==getuid(),info.st_nlink==1,info.st_size==Self.bytes,info.st_mode&0o077==0,info.st_dev==device,info.st_ino==inode,info.st_birthtimespec.tv_sec==birthSeconds,info.st_birthtimespec.tv_nsec==birthNanos else{return}
        _ = Darwin.unlink(url.path)
    }
}
