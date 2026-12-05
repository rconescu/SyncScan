import Foundation
import Darwin
import Combine

/// Short, private UNIX endpoints independent of deep resource/cache paths.
/// Cleanup never recursively deletes a resource tree or unexpected file.
struct GuestSocketDirectory {
    let url:URL
    private let device:dev_t,inode:ino_t
    init()throws {
        url=URL(fileURLWithPath:"/private/tmp/ss-radio-"+UUID().uuidString)
        try FileManager.default.createDirectory(at:url,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
        var info=stat();guard lstat(url.path,&info)==0,info.st_mode&S_IFMT==S_IFDIR,info.st_uid==getuid(),info.st_mode&0o077==0 else{throw GuestChannelError.invalid}
        device=info.st_dev;inode=info.st_ino
    }
    func cleanup(){
        var info=stat();guard lstat(url.path,&info)==0,info.st_mode&S_IFMT==S_IFDIR,info.st_uid==getuid(),info.st_dev==device,info.st_ino==inode else{return}
        for name in ["rfb.sock","qmp.sock"] {let path=url.appendingPathComponent(name).path;var entry=stat();if lstat(path,&entry)==0,entry.st_mode&S_IFMT==S_IFSOCK,entry.st_uid==getuid(){_ = Darwin.unlink(path)}}
        _ = Darwin.rmdir(url.path) // Nonempty/changed directories are preserved.
    }
}

/// Internal launcher receives only reviewed, owned resources. No arbitrary QEMU
/// command line, physical disk or network endpoint is accepted from the UI.
public struct EmulatorConfiguration {
    public let executable:URL, kernel:URL, directory:URL
    public let ownedMedia:URL?
    public let highSpeedHub:Bool,startupUSB:URL?
    public let sharedGraphicsRAM:Bool
    public let machine:String
    public init(executable:URL,kernel:URL,directory:URL,machine:String,ownedMedia:URL? = nil,highSpeedHub:Bool = false,startupUSB:URL? = nil,sharedGraphicsRAM:Bool = false)throws {
        guard ["virt-7.2","syncscan-omap5-components"].contains(machine),
              executable.path.hasPrefix("/opt/local/") || executable.path.hasPrefix("/opt/homebrew/") || executable.path.contains("/Library/Caches/SyncScanEngineering/"),
              !kernel.path.hasPrefix("/Volumes/"),!kernel.path.hasPrefix("/dev/"),
              kernel.standardizedFileURL==kernel.resolvingSymlinksInPath(),
              directory.standardizedFileURL==directory.resolvingSymlinksInPath(),
              kernel.path.hasPrefix(directory.path+"/") else { throw GuestChannelError.invalid }
        var info=stat();guard lstat(kernel.path,&info)==0,info.st_mode&S_IFMT==S_IFREG,info.st_size>0,info.st_size<=32*1024*1024 else{throw GuestChannelError.invalid}
        if let media=ownedMedia {
            guard machine=="syncscan-omap5-components",media==directory.appendingPathComponent("owned-emmc.raw"),media.standardizedFileURL==media.resolvingSymlinksInPath(),lstat(media.path,&info)==0,info.st_mode&S_IFMT==S_IFREG,info.st_uid==getuid(),info.st_nlink==1,info.st_size==64*1024*1024 else{throw GuestChannelError.invalid}
        }
        if highSpeedHub && machine != "syncscan-omap5-components" {throw GuestChannelError.invalid}
        if let usb=startupUSB {guard highSpeedHub,usb==directory.appendingPathComponent("owned-usb.raw"),usb.standardizedFileURL==usb.resolvingSymlinksInPath(),lstat(usb.path,&info)==0,info.st_mode&S_IFMT==S_IFREG,info.st_uid==getuid(),info.st_nlink==1,info.st_size==64*1024*1024 else{throw GuestChannelError.invalid}}
        self.executable=executable;self.kernel=kernel;self.directory=directory;self.machine=machine;self.ownedMedia=ownedMedia
        if sharedGraphicsRAM {
            let bridge=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Caches/SyncScanEngineering/software-graphics/build/bridge/syncscan-graphics-bridge")
            guard machine=="syncscan-omap5-components",executable==bridge,directory.path.hasPrefix("/private/tmp/ss-") else{throw GuestChannelError.invalid}
        }
        self.highSpeedHub=highSpeedHub;self.startupUSB=startupUSB;self.sharedGraphicsRAM=sharedGraphicsRAM
    }
}

/// QEMU ownership, actual RFB frames/input, QMP reset/shutdown and virtual USB.
/// There is deliberately no `SYNC booted` setter: that needs factory execution
/// evidence beyond the currently available components.
public final class EmulatorProcess {
    private let configuration:EmulatorConfiguration
    private var process:Process?
    private var framebuffer:GuestFramebuffer?
    private var control:GuestControl?
    private let lock=NSLock()
    private var stopped=false
    private var started=false
    private var errorPipe:Pipe?
    private var errorBytes=Data()
    private var phase="not launched"
    private var exitDescription=""
    private var sockets:GuestSocketDirectory?
    public var diagnostic:String { lock.lock();defer{lock.unlock()};return phase+" "+exitDescription+" "+String(decoding:errorBytes,as:UTF8.self) }
    public var frame:((GuestPixels)->Void)?
    public var failed:((Error)->Void)?
    public init(configuration:EmulatorConfiguration){self.configuration=configuration}
    private var genericReference:Bool { configuration.machine == "virt-7.2" }
    public var supportsVirtualUSB:Bool { ["virt-7.2","syncscan-omap5-components"].contains(configuration.machine) }
    public var running:Bool { lock.lock();let p=process,ready=started;lock.unlock();return ready && p?.isRunning == true }
    public func launch()throws {
        lock.lock();let available=process==nil && !stopped;lock.unlock();guard available else{throw GuestChannelError.invalid}
        let root=configuration.directory
        try FileManager.default.setAttributes([.posixPermissions:0o700],ofItemAtPath:root.path)
        let endpoints=try GuestSocketDirectory();var committed=false
        defer{if !committed{endpoints.cleanup()}}
        let channels=endpoints.url
        let task=Process()
        guard FileManager.default.isExecutableFile(atPath:"/usr/bin/sandbox-exec") else{throw GuestChannelError.invalid}
        func quoted(_ value:String)->String { String(data:try! JSONSerialization.data(withJSONObject:value,options:.fragmentsAllowed),encoding:.utf8)! }
        var reads=["/System","/usr","/bin","/sbin","/dev","/Library/Apple","/opt/local","/opt/homebrew","/private/etc","/private/var/db/dyld","/private/var/select",root.path,channels.path,configuration.executable.deletingLastPathComponent().path]
        // Internal owned-code graphics adapter only. No consumer mode or
        // paths supplied by imported data; the qualifier verifies all hashes.
        let engineering=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Caches/SyncScanEngineering")
        if configuration.executable == engineering.appendingPathComponent("software-graphics/build/bridge/syncscan-graphics-bridge") {
            reads.removeAll{$0=="/dev"};reads += ["/dev/null","/dev/random","/dev/urandom","/dev/fd"]
            reads += [engineering.appendingPathComponent("omap5-lab/build/qemu/qemu-system-arm").path,
                      "/Library/Developer/CommandLineTools/usr/lib/clang",
                      engineering.appendingPathComponent("software-graphics/build/softpipe/src/gallium/targets/osmesa").path,
                      engineering.appendingPathComponent("software-graphics/build/softpipe/src/mapi/shared-glapi").path,
                      engineering.appendingPathComponent("software-graphics/build/egl-core").path]
        }
        let profile="(version 1)(deny default)(allow process* sysctl-read mach-lookup)(allow file-read-metadata)(allow file-read* (literal \"/\") "+reads.map{"(subpath "+quoted($0)+")"}.joined(separator:" ")+")(allow file-write* (literal \"/dev/null\") (subpath "+quoted(root.path)+") (subpath "+quoted(channels.path)+"))(allow network* (local unix-socket))"
        let sandbox=root.appendingPathComponent("guest.sb");try profile.write(to:sandbox,atomically:true,encoding:.utf8)
        task.executableURL=URL(fileURLWithPath:"/usr/bin/sandbox-exec")
        task.arguments=["-f",sandbox.path,configuration.executable.path,"-M",configuration.machine,"-cpu","cortex-a15","-m","256","-smp","1","-nodefaults","-net","none","-display","none","-serial",genericReference ? "null" : "stdio","-monitor","none","-vnc","unix:"+channels.appendingPathComponent("rfb.sock").path,"-qmp","unix:"+channels.appendingPathComponent("qmp.sock").path+",server=on,wait=off"]
        if genericReference { task.arguments! += ["-kernel",configuration.kernel.path] } else {
            task.arguments! += ["-L",root.path,"-device","loader,file="+configuration.kernel.path+",cpu-num=0"]
            if configuration.highSpeedHub {task.arguments! += ["-device","usb-hub,id=radio-hub,bus=usb-bus.0,port=1,ports=2,high-speed=on","-device","usb-tablet,bus=usb-bus.0,port=1.1,usb_version=2"]}
            else{task.arguments! += ["-device","usb-tablet,bus=usb-bus.0,usb_version=2"]}
        }
        if genericReference { task.arguments! += ["-device","ramfb","-device","qemu-xhci,id=usb","-device","usb-tablet,bus=usb.0"] }
        if let media=configuration.ownedMedia {let overlay=try GuestDiskOverlay.prepare(source:media,root:root,profile:sandbox);task.arguments! += ["-drive","if=sd,index=0,id=owned-emmc,file="+overlay.path+",format=qcow2,cache=writethrough"]}
        if let usb=configuration.startupUSB {
            let node:[String:Any]=["driver":"raw","node-name":"radio-media","read-only":true,"file":["driver":"file","filename":usb.path]]
            task.arguments! += ["-blockdev",String(data:try JSONSerialization.data(withJSONObject:node),encoding:.utf8)!,"-device","usb-storage,id=radio-usb,drive=radio-media,bus=usb-bus.0,port=1.2"]
        }
        var graphicsRAM:URL?
        if configuration.sharedGraphicsRAM {
            let path=root.appendingPathComponent("owned-graphics-ram.bin")
            let fd=Darwin.open(path.path,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0o600)
            guard fd>=0 else{throw GuestChannelError.invalid}
            let truncated=ftruncate(fd,256*1024*1024)==0;_ = Darwin.close(fd)
            guard truncated else{throw GuestChannelError.invalid}
            task.arguments! += ["-object","memory-backend-file,id=graphics-ram,size=268435456,mem-path="+path.path+",share=on","-machine","memory-backend=graphics-ram"]
            graphicsRAM=path
        }
        task.environment=["PATH":"/usr/bin:/bin","TMPDIR":root.path,"GALLIUM_DRIVER":"softpipe","MESA_SHADER_CACHE_DISABLE":"true","MESA_GLTHREAD":"false","ASAN_OPTIONS":"detect_leaks=0:abort_on_error=1:halt_on_error=1","UBSAN_OPTIONS":"halt_on_error=1:print_stacktrace=0"]
        if let graphicsRAM{task.environment!["SS_OWNED_GRAPHICS_RAM"]=graphicsRAM.path}
        task.standardInput=FileHandle.nullDevice;task.standardOutput=FileHandle.nullDevice
        let errors=Pipe();errorPipe=errors;task.standardError=errors
        if !genericReference { task.standardOutput=errors.fileHandleForWriting }
        errors.fileHandleForReading.readabilityHandler={ [weak self] handle in
            let bytes=handle.availableData
            if bytes.isEmpty{handle.readabilityHandler=nil;try? handle.close();return}
            guard let self else{return}
            self.lock.lock();let overflow=self.errorBytes.count+bytes.count>65536;self.errorBytes.append(bytes.prefix(max(0,65536-self.errorBytes.count)));self.lock.unlock()
            if overflow{self.failed?(GuestChannelError.invalid);self.stop()}
        }
        task.terminationHandler={ [weak self] child in guard let self else{return};self.lock.lock();self.exitDescription="exit=\(child.terminationStatus) reason=\(child.terminationReason.rawValue)";let unexpected = !self.stopped;self.lock.unlock();if unexpected{self.failed?(GuestChannelError.closed)};self.stop() }
        lock.lock();guard process==nil,!stopped else{lock.unlock();throw GuestChannelError.invalid};process=task;sockets=endpoints;lock.unlock()
        try task.run();try? errors.fileHandleForWriting.close()
        lock.lock();started=true;let cancelled=stopped;lock.unlock()
        if cancelled{if task.isRunning{task.terminate()};task.waitUntilExit();throw GuestChannelError.closed}
        committed=true
        DispatchQueue.global(qos:.userInitiated).async{[weak self] in
            guard let self else{return}
            do {
                let end=Date().addingTimeInterval(10)
                while !FileManager.default.fileExists(atPath:channels.appendingPathComponent("qmp.sock").path) {
                    guard self.running,Date()<end else{throw GuestChannelError.timedOut};Thread.sleep(forTimeInterval:0.02)
                }
                self.lock.lock();self.phase="QMP handshake";self.lock.unlock()
                let qmp=try GuestControl(path:channels.appendingPathComponent("qmp.sock").path)
                self.lock.lock();self.phase="RFB connect";self.lock.unlock()
                let pixels=try GuestFramebuffer(path:channels.appendingPathComponent("rfb.sock").path)
                self.lock.lock();guard !self.stopped else{self.lock.unlock();qmp.close();pixels.close();return};self.control=qmp;self.framebuffer=pixels;self.lock.unlock()
                self.lock.lock();self.phase="RFB handshake";self.lock.unlock()
                try pixels.handshake()
                self.lock.lock();self.phase="RFB updates";self.lock.unlock()
                while self.running {if let output=try pixels.next(){self.frame?(output)}}
            }catch{self.lock.lock();let report = !self.stopped;self.lock.unlock();if report{self.failed?(error)};self.stop()}
        }
    }
    public func touch(x:UInt16,y:UInt16,down:Bool)throws {guard supportsVirtualUSB,let framebuffer else{throw GuestChannelError.invalid};try framebuffer.touch(x:x,y:y,down:down)}
    public func restart()throws {guard let control else{throw GuestChannelError.closed};_ = try control.command("system_reset")}
    public func stageAndInsertUSB(source:URL)throws {
        guard supportsVirtualUSB,source.isFileURL,!source.path.hasPrefix("/dev/"),source.standardizedFileURL==source.resolvingSymlinksInPath(),["img","raw"].contains(source.pathExtension.lowercased()) else{throw GuestChannelError.invalid}
        var info=stat();guard lstat(source.path,&info)==0,info.st_mode&S_IFMT==S_IFREG,info.st_size>0,info.st_size<=2*1024*1024*1024 else{throw GuestChannelError.invalid}
        let free=try configuration.directory.resourceValues(forKeys:[.volumeAvailableCapacityKey]).volumeAvailableCapacity ?? 0
        guard Int64(free)>info.st_size+8*1024*1024 else{throw GuestChannelError.invalid}
        let copy=configuration.directory.appendingPathComponent("inserted-usb.raw")
        guard !FileManager.default.fileExists(atPath:copy.path) else{throw GuestChannelError.invalid}
        try FileManager.default.copyItem(at:source,to:copy)
        do{try insertUSB(copy:copy)}catch{try? FileManager.default.removeItem(at:copy);throw error}
    }
    public func insertUSB(copy:URL)throws {
        // Only a disposable private copy is writable. Never a source image,
        // mounted removable volume or physical device. Results remain private.
        let root=configuration.directory
        guard supportsVirtualUSB,copy.path.hasPrefix(root.path+"/"),copy.standardizedFileURL==copy.resolvingSymlinksInPath(),let control else{throw GuestChannelError.invalid}
        var info=stat();guard lstat(copy.path,&info)==0,info.st_mode&S_IFMT==S_IFREG,info.st_size>0,info.st_size<=2*1024*1024*1024 else{throw GuestChannelError.invalid}
        _ = try control.command("blockdev-add",arguments:["driver":"raw","node-name":"radio-media","file":["driver":"file","filename":copy.path]])
        var device:[String:Any]=["driver":"usb-storage","drive":"radio-media","id":"radio-usb"]
        if configuration.highSpeedHub{device["bus"]="usb-bus.0";device["port"]="1.2"}
        do{_ = try control.command("device_add",arguments:device)}
        catch{_ = try? control.command("blockdev-del",arguments:["node-name":"radio-media"]);throw error}
    }
    public func requestUSBRemoval()throws {guard let control else{throw GuestChannelError.closed};_ = try control.command("device_del",arguments:["id":"radio-usb"]);try control.waitForRemoval("radio-usb");_ = try control.command("blockdev-del",arguments:["node-name":"radio-media"])}
    public func pointerDevices()throws->[String:Any]{guard let control else{throw GuestChannelError.closed};return try control.command("query-mice")}
    // Fixed read-only engineering query; no consumer UI or arbitrary monitor API.
    public func engineeringCPUState()throws->String {guard let control else{throw GuestChannelError.closed};let r=try control.command("human-monitor-command",arguments:["command-line":"info registers"]);return r["return"] as? String ?? "Unavailable"}
    public func blocks()throws->[String:Any]{guard let control else{throw GuestChannelError.closed};return try control.command("query-block")}
    public func stop(){
        lock.lock();if stopped{lock.unlock();return};stopped=true
        let f=framebuffer,q=control,p=process,ready=started,endpoints=sockets;lock.unlock()
        f?.close()
        q?.close()
        if ready,let p {DispatchQueue.global().async{if p.isRunning{p.terminate()};for _ in 0..<20{if !p.isRunning{break};Thread.sleep(forTimeInterval:0.05)};if p.isRunning{p.terminate()};for _ in 0..<20{if !p.isRunning{break};Thread.sleep(forTimeInterval:0.05)};if p.isRunning{Darwin.kill(p.processIdentifier,SIGKILL)};p.waitUntilExit();endpoints?.cleanup()}}
    }
    /// App termination must wait for its owned child, not abandon an async stop.
    public func stopAndWait(){
        stop();lock.lock();let p=process,ready=started,endpoints=sockets;lock.unlock()
        if ready,let p {for _ in 0..<80{if !p.isRunning{break};Thread.sleep(forTimeInterval:0.05)};if p.isRunning{Darwin.kill(p.processIdentifier,SIGKILL)};p.waitUntilExit();endpoints?.cleanup()}
    }
    deinit{stop()}
}
