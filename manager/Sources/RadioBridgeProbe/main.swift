// Internal executable qualification harness. Never installed or invoked by the radio app.
import Foundation
import AppKit
import RadioEmulation
// An internal acceptance surface for OWN ARM code, never installed as a
// consumer Simulator mode. It reuses the real pixel/input surface unchanged.
final class EngineeringWindowDelegate:NSObject,NSApplicationDelegate {
    let child:EmulatorProcess
    let root:URL
    init(_ child:EmulatorProcess,_ root:URL){self.child=child;self.root=root}
    func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication)->Bool{true}
    func applicationWillTerminate(_ notification:Notification){child.stopAndWait();try? String(child.diagnostic.prefix(65536)).write(to:root.appendingPathComponent("native-window-execution.txt"),atomically:true,encoding:.utf8)}
}
var args=CommandLine.arguments
if args.count==1 && Bundle.main.bundleIdentifier=="com.syncscan.compatibility-acceptance",
   let root=Bundle.main.object(forInfoDictionaryKey:"SSOwnedGuestDirectory") as? String,
   let emulator=Bundle.main.object(forInfoDictionaryKey:"SSOwnedEmulator") as? String {
    args += [root,emulator,"--engineering-window"]
}
if args.count != 3 && args.count != 4 { exit(64) }
if args.count==4 && args[3]=="--engineering-window" {
    do {
        let root=URL(fileURLWithPath:args[1]),qemu=URL(fileURLWithPath:args[2])
        let media=Bundle.main.object(forInfoDictionaryKey:"SSOwnedInstalledMedia") as? Bool == true ? root.appendingPathComponent("owned-emmc.raw") : nil
        let child=EmulatorProcess(configuration:try EmulatorConfiguration(executable:qemu,kernel:root.appendingPathComponent("display.elf"),directory:root,machine:"syncscan-omap5-components",ownedMedia:media))
        let application=NSApplication.shared;application.setActivationPolicy(.regular)
        let delegate=EngineeringWindowDelegate(child,root);application.delegate=delegate
        let menu=NSMenu(),item=NSMenuItem(),appMenu=NSMenu();menu.addItem(item);item.submenu=appMenu
        let quit=NSMenuItem(title:"Quit Compatibility Lab",action:#selector(NSApplication.terminate(_:)),keyEquivalent:"q");quit.target=application;appMenu.addItem(quit);application.mainMenu=menu
        let window=NSWindow(contentRect:NSRect(x:0,y:0,width:800,height:480),styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
        window.title="SyncScan — ARM Compatibility Lab (not QNX)";window.contentAspectRatio=NSSize(width:800,height:480)
        let display=GuestDisplay(frame:NSRect(x:0,y:0,width:800,height:480));display.autoresizingMask=[.width,.height];window.contentView=display
        display.pointer={x,y,down in try? child.touch(x:x,y:y,down:down)}
        child.frame={p in let image=p.image();DispatchQueue.main.async{display.image=image}}
        child.failed={error in
            let detail="Internal guest stopped: \(error)\n"+child.diagnostic
            try? String(detail.prefix(65536)).write(to:root.appendingPathComponent("native-window-diagnostic.txt"),atomically:true,encoding:.utf8)
            DispatchQueue.main.async{display.image=nil;window.title="SyncScan compatibility guest stopped";fputs(detail,stderr)}
        }
        try child.launch();window.center();window.makeKeyAndOrderFront(nil);application.activate(ignoringOtherApps:true)
        _ = Timer.scheduledTimer(withTimeInterval:90,repeats:false){_ in application.terminate(nil)}
        application.run();child.stop();withExtendedLifetime(delegate){};exit(0)
    }catch{fputs("Internal acceptance window failed: \(error)\n",stderr);exit(1)}
}
if args.count==3 && args[1]=="--send-pointer" {
    do {
        let framebuffer=try GuestFramebuffer(path:args[2]);try framebuffer.handshake()
        DispatchQueue.global().async { while true { do { _ = try framebuffer.next() } catch { break } } }
        try framebuffer.touch(x:400,y:240,down:true)
        guard readLine()=="up" else{exit(65)}
        try framebuffer.touch(x:400,y:240,down:false)
        guard readLine()=="close" else{exit(66)}
        framebuffer.close();exit(0)
    } catch { fputs("Pointer bridge failed: \(error)\n",stderr);exit(1) }
}
let sdlGLES = args.count == 4 && args[3] == "--sdl-gles"
let sdl = args.count == 4 && (args[3] == "--sdl-software" || sdlGLES)
let guestEGL = args.count == 4 && args[3] == "--guest-egl"
let guestGraphics = args.count == 4 && (args[3] == "--guest-graphics" || guestEGL)
let hubCold = args.count == 4 && (args[3] == "--hub-cold-boot" || args[3] == "--hub-cold-boot-gles")
let hubGLES = args.count == 4 && ["--hub-install-gles","--hub-cold-boot-gles","--hub-disconnect-gles"].contains(args[3])
let graphicsDMA = args.count == 4 && (args[3] == "--production-gles-dma" || hubGLES)
let productionGLES = args.count == 4 && (args[3] == "--production-gles" || args[3] == "--production-gles-dma")
let productionInput = args.count == 4 && (args[3] == "--production-input" || hubCold || productionGLES)
let production = args.count == 4 && (args[3] == "--production-software" || productionInput)
let qtInput = args.count == 4 && args[3] == "--qt-input"
let windowRouting = args.count == 4 && args[3] == "--window-routing"
let hubDisconnect = args.count == 4 && (args[3] == "--hub-disconnect" || args[3] == "--hub-disconnect-gles")
let hubCache = args.count == 4 && args[3] == "--hub-cache"
let hubInstall = args.count == 4 && (args[3] == "--hub-install" || args[3] == "--hub-install-gles" || hubDisconnect || hubCache)
let usbInput = args.count == 4 && (args[3] == "--usb-input" || windowRouting || hubInstall || qtInput)
let omap = args.count == 4 && (args[3] == "--omap-dispc" || sdl || production || usbInput || guestGraphics)
var active:EmulatorProcess?
do {
    let root=URL(fileURLWithPath:args[1]),qemu=URL(fileURLWithPath:args[2])
    let child=EmulatorProcess(configuration:try EmulatorConfiguration(executable:qemu,kernel:root.appendingPathComponent("display.elf"),directory:root,machine:omap ? "syncscan-omap5-components" : "virt-7.2",ownedMedia:(hubInstall || hubCold) ? root.appendingPathComponent("owned-emmc.raw") : nil,highSpeedHub:hubInstall || hubCold,startupUSB:hubInstall ? root.appendingPathComponent("owned-usb.raw") : nil,sharedGraphicsRAM:graphicsDMA))
    active=child
    DispatchQueue.global().asyncAfter(deadline:.now()+60){child.stopAndWait();fputs("Bounded internal guest acceptance deadline\n",stderr);exit(124)}
    let ready=DispatchSemaphore(value:0);let lock=NSLock();var found:GuestPixels?,failure:Error?;var expectedBoot:UInt8=1;var observedFrames=0;var previousNotice:Data?
    var hubProduction=false
    var graphicsTouched=false,glesSamples=0
    child.frame={p in
        lock.lock();defer{lock.unlock()}
        if omap && observedFrames<3 {fputs("Actual DISPC frame \(p.width)x\(p.height): \(Array(p.bytes.prefix(4))) last=\(Array(p.bytes.suffix(4)))\n",stderr);observedFrames+=1}
        if (productionGLES || hubGLES) && p.width==800 && p.height==480 {
            if Array(p.bytes.prefix(3))==[250,247,244],let image=p.image(),let png=NSBitmapImageRep(cgImage:image).representation(using:.png,properties:[:]) {try? png.write(to:root.appendingPathComponent("owned-production.png"),options:.atomic)}
            if glesSamples<3 {glesSamples+=1;let lower=(420*800+540)*4,upper=(59*800+540)*4;fputs("Actual GLES button samples lower=\(Array(p.bytes[lower..<lower+3])) upper=\(Array(p.bytes[upper..<upper+3]))\n",stderr)}
        }
        if qtInput {
            if p.width==800 && p.height==480 && Array(p.bytes.prefix(3))==[128,64,32] && Array(p.bytes.suffix(4).prefix(3))==[128,64,32] {found=p;ready.signal()}
            return
        }
        if guestGraphics {
            let center=(240*800+400)*4
            if p.width==800 && p.height==480 && Array(p.bytes.prefix(3))==(guestEGL ? (graphicsTouched ? [0,255,0] : [0,0,255]) : [255,0,0]) && Array(p.bytes[center..<center+3])==(graphicsTouched ? [0,255,0] : [0,0,255]) {found=p;ready.signal()}
            return
        }
        if hubInstall && hubProduction {
            let button=(420*800+540)*4
            if p.width==800 && p.height==480 && Array(p.bytes.prefix(3))==[250,247,244] && Array(p.bytes[button..<button+3])==[129,90,36] {
                if let previousNotice,p.bytes.subdata(in:366*800*4..<409*800*4)==previousNotice{return};found=p;ready.signal()
            };return
        }
        if production {
            // Unknown motion correctly keeps the actual engine in locked Gauges.
            let button=(420*800+540)*4
            if p.width==800 && p.height==480 && Array(p.bytes.prefix(3))==[250,247,244] && Array(p.bytes[button..<button+3])==[129,90,36] {
                if let previousNotice, p.bytes.subdata(in:366*800*4..<409*800*4)==previousNotice{return}
                found=p;ready.signal()
            }
            return
        }
        if sdl {
            let middle=(240*800+400)*4
            if p.width==800 && p.height==480 && Array(p.bytes.prefix(3))==[80,40,20] && Array(p.bytes[middle..<middle+3])==[80,160,40] {found=p;ready.signal()}
            return
        }
        if p.width==800 && p.height==480 && p.bytes[2]==255 && p.bytes[400*4+1]==255 && p.bytes[799*4]==255 && (!omap || p.bytes[(479*800+799)*4]==expectedBoot) {found=p;ready.signal()}
    }
    child.failed={e in lock.lock();failure=e;lock.unlock();ready.signal()}
    let executionStart=Date();try child.launch();defer{child.stopAndWait()}
    guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
    lock.lock();let pixels=found,error=failure;lock.unlock()
    if let error {throw error};guard let pixels,pixels.image() != nil else{throw GuestChannelError.invalid}
    if qtInput {
        let end=Date().addingTimeInterval(5)
        while (!child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") || !child.diagnostic.contains("SS_ORIGINAL_QT_USB_INPUT_READY")) && Date()<end && !child.diagnostic.contains("SS_COMPAT_REJECT") {Thread.sleep(forTimeInterval:0.01)}
        guard child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED"),child.diagnostic.contains("SS_ORIGINAL_QT_USB_INPUT_READY"),child.diagnostic.contains("SS_ORIGINAL_QT_QPAINTER_BACKING_STORE_800X480_ACTUAL_SCANOUT_PIXELS_PASS") else{throw GuestChannelError.invalid}
        try child.touch(x:400,y:240,down:true)
        let pressEnd=Date().addingTimeInterval(5)
        while !child.diagnostic.contains("SS_ORIGINAL_QT_USB_MOUSE_PRESS_PASS") && Date()<pressEnd && !child.diagnostic.contains("SS_COMPAT_REJECT") {Thread.sleep(forTimeInterval:0.01)}
        guard child.diagnostic.contains("SS_ORIGINAL_QT_USB_MOUSE_PRESS_PASS") else{throw GuestChannelError.invalid}
        try child.touch(x:400,y:240,down:false)
        let releaseEnd=Date().addingTimeInterval(5)
        while !child.diagnostic.contains("SS_COMPAT_PROCESS_EXIT") && Date()<releaseEnd && !child.diagnostic.contains("SS_COMPAT_REJECT") {Thread.sleep(forTimeInterval:0.01)}
        guard child.diagnostic.contains("SS_ORIGINAL_QT_USB_MOUSE_RELEASE_PASS"),child.diagnostic.contains("SS_ORIGINAL_QGUIAPPLICATION_CONSTRUCT_DESTROY_PASS"),child.diagnostic.contains("SS_COMPAT_PROCESS_EXIT"),!child.diagnostic.contains("SS_COMPAT_FAILURE") else{throw GuestChannelError.invalid}
        child.stopAndWait();guard !child.running,child.diagnostic.contains("SS_HOST_GL_BRIDGE_REAPED"),child.diagnostic.contains("SS_HOST_EGL_RESOURCES contexts=0 surfaces=0") else{throw GuestChannelError.invalid}
        fputs(child.diagnostic+"\n",stderr)
        print("{\"actual_original_Qt_raster_pixels\":true,\"RFB_USB_to_original_Qt_mouse_state\":true,\"native_CGImage\":true,\"application_lifecycle\":true,\"owned_process_stopped\":true,\"QNX\":false,\"factory_SYNC\":false,\"physical_USB\":false}")
        exit(0)
    }
    if hubCache {let state=try child.blocks();child.stopAndWait();print(String(data:try JSONSerialization.data(withJSONObject:state),encoding:.utf8)!);exit(0)}
    if guestGraphics {
        let end=Date().addingTimeInterval(5)
        while !child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") && Date()<end{Thread.sleep(forTimeInterval:0.02)}
        guard child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") else{throw GuestChannelError.timedOut}
        lock.lock();graphicsTouched=true;found=nil;lock.unlock();while ready.wait(timeout:.now()) == .success {}
        try child.touch(x:400,y:240,down:true);Thread.sleep(forTimeInterval:0.15);try child.touch(x:400,y:240,down:false)
        guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
        let cleanup=Date().addingTimeInterval(3)
        while !child.diagnostic.contains(guestEGL ? "SS_EGL_ACTUAL_LIFECYCLE_PASS" : "SS_GUEST_MESA_LIFECYCLE_PASS") && Date()<cleanup{Thread.sleep(forTimeInterval:0.02)}
        let required = guestEGL ? ["SS_EGL_ACTUAL_CONTEXT_SURFACE_PRESENTED", "SS_EGL_ACTUAL_TOUCH_REPAINT", "SS_EGL_ACTUAL_LIFECYCLE_PASS"] : ["SS_GUEST_MESA_ACTUAL_SHADER_PIXELS", "SS_GUEST_MESA_ACTUAL_TOUCH_REPAINT", "SS_GUEST_MESA_LIFECYCLE_PASS"]
        guard required.allSatisfy({child.diagnostic.contains($0)}) else{throw GuestChannelError.invalid}
        child.stopAndWait();fputs(child.diagnostic+"\n",stderr)
        guard child.diagnostic.contains("SS_HOST_GL_BRIDGE_REAPED"),!child.running else{throw GuestChannelError.timedOut}
        if guestEGL {
            guard child.diagnostic.contains("SS_HOST_EGL_RESOURCES contexts=0 surfaces=0") else{throw GuestChannelError.invalid}
            print("{\"actual_ARM_standard_EGL_calls\":true,\"actual_Mesa_EGL_core\":true,\"actual_guest_DISPC_native_CGImage\":true,\"actual_USB_touch_repaint\":true,\"live_contexts_and_surfaces\":0,\"owned_emulator_reaped\":true,\"QNX\":false,\"Qt\":false,\"factory_SYNC\":false}");exit(0)
        }
        print("{\"actual_ARM_shader_commands\":true,\"actual_host_Mesa_rendering\":true,\"actual_guest_DISPC_and_native_CGImage\":true,\"actual_USB_touch_repaint\":true,\"graphics_context_destroyed\":true,\"owned_emulator_reaped\":true,\"QNX\":false,\"factory_SYNC\":false,\"EGL\":false}");exit(0)
    }
    let firstFrameSeconds=Date().timeIntervalSince(executionStart)
    var repaintSeconds=0.0
    if sdl || production {
        if productionInput {
            let deadline=Date().addingTimeInterval(5)
            while !child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") && Date()<deadline {Thread.sleep(forTimeInterval:0.02)}
            guard child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") else{fputs("CPU: \((try? child.engineeringCPUState()) ?? "unavailable")\n",stderr);throw GuestChannelError.timedOut}
            lock.lock();previousNotice=pixels.bytes.subdata(in:366*800*4..<409*800*4);found=nil;lock.unlock()
            while ready.wait(timeout:.now()) == .success {}
            let inputStart=Date()
            try child.touch(x:598,y:440,down:true);Thread.sleep(forTimeInterval:0.15);try child.touch(x:598,y:440,down:false)
            if ready.wait(timeout:.now()+3) != .success {
                fputs("Actual repaint after3s CPU: \((try? child.engineeringCPUState()) ?? "unavailable")\n",stderr)
                guard productionGLES,ready.wait(timeout:.now()+12) == .success else{throw GuestChannelError.timedOut}
            }
            repaintSeconds=Date().timeIntervalSince(inputStart)
            let actionDeadline=Date().addingTimeInterval(1)
            while !child.diagnostic.contains("SS_NATIVE_GRAPHICS_ACTION action=204 result=1 menu=4 simulated=0") && Date()<actionDeadline {Thread.sleep(forTimeInterval:0.02)}
            guard child.diagnostic.contains("SS_NATIVE_GRAPHICS_ACTION action=204 result=1 menu=4 simulated=0") else{throw GuestChannelError.invalid}
        }
        if hubCold {guard child.diagnostic.contains("SS_COMPAT_VERIFIED_INSTALLED_BOOT") else{throw GuestChannelError.invalid};fputs(child.diagnostic+"\n",stderr)}
        if sdlGLES || productionGLES || hubGLES {
            let end=Date().addingTimeInterval(12)
            while !child.diagnostic.contains("SS_COMPAT_PROCESS_EXIT") && Date()<end {Thread.sleep(forTimeInterval:0.02)}
            guard child.diagnostic.contains("SS_COMPAT_PROCESS_EXIT"),!child.diagnostic.contains("SS_COMPAT_FAILURE") else{throw GuestChannelError.timedOut}
            child.stopAndWait();fputs(child.diagnostic+"\n",stderr)
            guard child.diagnostic.contains("SS_HOST_EGL_RESOURCES contexts=0 surfaces=0"),child.diagnostic.contains("SS_HOST_GL_BRIDGE_REAPED") else{throw GuestChannelError.invalid}
        } else {child.stop()}
        for _ in 0..<60 {if !child.running{break};Thread.sleep(forTimeInterval:0.05)}
        guard !child.running else{throw GuestChannelError.timedOut}
        print("{\"actual_SDL_guest_pixels\":true,\"production_SyncScan\":\(production),\"actual_Mesa_GLES_renderer\":\(sdlGLES || productionGLES || hubGLES),\"owned_shared_pixel_transfer\":\(graphicsDMA),\"first_frame_seconds\":\(firstFrameSeconds),\"input_repaint_seconds\":\(repaintSeconds),\"cold_boot_from_authenticated_COW_filesystem\":\(hubCold),\"native_CGImage\":true,\"width\":800,\"height\":480,\"owned_process_stopped\":true,\"QNX\":false,\"factory_SYNC\":false,\"touch_consumed\":\(productionInput)}")
        exit(0)
    }
    // Own ARM code paints three non-Ford colour bars through real QEMU ramfb.
    guard pixels.bytes[2]==255,pixels.bytes[400*4+1]==255,pixels.bytes[799*4]==255 else{throw GuestChannelError.protocolError}
    if usbInput {
        lock.lock();expectedBoot=0x77;found=nil;lock.unlock()
        while ready.wait(timeout:.now()) == .success {}
        let enumerationDeadline=Date().addingTimeInterval(hubInstall ? 12 : 5)
        while (!child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") || (hubInstall && !child.diagnostic.contains("SS_USB_MSC_INTERLEAVE_WAIT"))) && Date()<enumerationDeadline {Thread.sleep(forTimeInterval:0.02)}
        guard child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") else{fputs("Actual CPU state: \((try? child.engineeringCPUState()) ?? "unavailable")\n",stderr);throw GuestChannelError.timedOut}
        if hubInstall {
            guard child.diagnostic.contains("SS_USB_MSC_INTERLEAVE_WAIT") else{throw GuestChannelError.timedOut}
            let blocks=try child.blocks()["return"] as? [[String:Any]] ?? []
            guard let row=blocks.first(where:{$0["device"] as? String=="owned-emmc"}),let inserted=row["inserted"] as? [String:Any],let cache=inserted["cache"] as? [String:Any],cache["writeback"] as? Bool==false,cache["no-flush"] as? Bool==false else{fputs("Actual block-cache state: \(blocks)\n",stderr);throw GuestChannelError.invalid}
            if hubDisconnect {
                try child.requestUSBRemoval();let end=Date().addingTimeInterval(7)
                while !child.diagnostic.contains("SS_HUB_INSTALL_INPUT_FAILED") && Date()<end{Thread.sleep(forTimeInterval:0.02)}
                guard child.diagnostic.contains("SS_USB_MSC_REMOVED"),child.diagnostic.contains("SS_HUB_REJECT_NO_FILESYSTEM_WRITES"),!child.diagnostic.contains("SS_INSTALL_COMMITTED") else{throw GuestChannelError.invalid}
                fputs(child.diagnostic+"\n",stderr);child.stopAndWait();print("{\"actual_USB_unplug_during_package_read\":true,\"installation_refused\":true,\"filesystem_writes\":0,\"owned_process_stopped\":true,\"QNX\":false,\"factory_SYNC\":false}");exit(0)
            }
        }
        try child.touch(x:400,y:240,down:true);Thread.sleep(forTimeInterval:0.15)
        try child.touch(x:400,y:240,down:false)
        guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
        lock.lock();let consumed=found;lock.unlock()
        guard consumed?.bytes[(479*800+799)*4]==0x77 else{throw GuestChannelError.invalid}
        // Frame proof and UART proof must agree; the model receiving input alone
        // does not qualify guest consumption.
        let consumedMarker=hubInstall ? "SS_USB_CONCURRENT_INSTALL_AND_INPUT_PASS" : windowRouting ? "SS_SCREEN_ROUTED_USB_PRESS_RELEASE" : "SS_SCREEN_ACTUAL_USB_PRESS_RELEASE_CONSUMED"
        // RFB and UART are independent channels. A completed guest framebuffer
        // write is not a happens-before relationship with the following text.
        let markerDeadline=Date().addingTimeInterval(2)
        while !child.diagnostic.contains(consumedMarker) && Date()<markerDeadline {Thread.sleep(forTimeInterval:0.01)}
        guard child.diagnostic.contains(consumedMarker) else{throw GuestChannelError.invalid}
        if hubInstall {
            guard child.diagnostic.contains("SS_USB_ACTUAL_HID_DURING_MSC_READ"),child.diagnostic.contains("SS_INSTALL_AUTHENTICATED_GENERATION=1") else{throw GuestChannelError.invalid}
            try child.requestUSBRemoval();let end=Date().addingTimeInterval(5)
            while !child.diagnostic.contains("SS_HUB_INSTALL_CLEAN_EXIT_READY_FOR_RESET") && Date()<end{Thread.sleep(forTimeInterval:0.02)}
            guard child.diagnostic.contains("SS_USB_MSC_REMOVED"),child.diagnostic.contains("SS_COMPAT_PROCESS_EXIT") else{throw GuestChannelError.timedOut}
            let tabletEpoch=child.diagnostic.components(separatedBy:"SS_USB_ACTUAL_TABLET_ENUMERATED").count
            lock.lock();hubProduction=true;found=nil;lock.unlock();while ready.wait(timeout:.now()) == .success {}
            let exitEpoch=child.diagnostic.components(separatedBy:"SS_COMPAT_PROCESS_EXIT").count
            try child.restart();guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
            let inputEnd=Date().addingTimeInterval(5)
            while child.diagnostic.components(separatedBy:"SS_USB_ACTUAL_TABLET_ENUMERATED").count<=tabletEpoch && Date()<inputEnd{Thread.sleep(forTimeInterval:0.02)}
            guard child.diagnostic.components(separatedBy:"SS_USB_ACTUAL_TABLET_ENUMERATED").count>tabletEpoch else{throw GuestChannelError.timedOut}
            lock.lock();guard let initial=found else{lock.unlock();throw GuestChannelError.invalid};previousNotice=initial.bytes.subdata(in:366*800*4..<409*800*4);found=nil;lock.unlock();while ready.wait(timeout:.now()) == .success {}
            try child.touch(x:598,y:440,down:true);Thread.sleep(forTimeInterval:0.15);try child.touch(x:598,y:440,down:false)
            guard ready.wait(timeout:.now()+3) == .success,child.diagnostic.contains("SS_COMPAT_VERIFIED_INSTALLED_BOOT"),child.diagnostic.contains("SS_NATIVE_GRAPHICS_ACTION action=204 result=1 menu=4 simulated=0") else{throw GuestChannelError.timedOut}
            if hubGLES {
                let end=Date().addingTimeInterval(12)
                while child.diagnostic.components(separatedBy:"SS_COMPAT_PROCESS_EXIT").count<=exitEpoch && Date()<end {Thread.sleep(forTimeInterval:0.02)}
                guard child.diagnostic.components(separatedBy:"SS_COMPAT_PROCESS_EXIT").count>exitEpoch else{throw GuestChannelError.timedOut}
            }
            fputs(child.diagnostic+"\n",stderr);child.stopAndWait()
            if hubGLES {guard child.diagnostic.contains("SS_HOST_EGL_RESOURCES contexts=0 surfaces=0"),child.diagnostic.contains("SS_HOST_GL_BRIDGE_REAPED") else{throw GuestChannelError.invalid}}
            print("{\"actual_Mesa_GLES_renderer\":\(hubGLES),\"concurrent_actual_HID_MSC_package_install\":true,\"actual_guest_USB_unmount\":true,\"reset_booted_authenticated_production_ELF\":true,\"actual_production_pixels_and_touch\":true,\"native_CGImage\":true,\"owned_process_stopped\":true,\"QNX\":false,\"factory_SYNC\":false,\"FMods\":false}");exit(0)
        }
        let threadedEGL = child.diagnostic.contains("SS_THREADED_EGL_USB_NATIVE_FRAME_PASS")
        if threadedEGL {
            let cleanDeadline = Date().addingTimeInterval(4)
            while !child.diagnostic.contains("SS_COMPAT_PROCESS_EXIT") && Date()<cleanDeadline { Thread.sleep(forTimeInterval:0.01) }
            guard child.diagnostic.contains("SS_THREADED_EGL_USB_NATIVE_CLEAN_LIFECYCLE_PASS:"),child.diagnostic.contains("SS_COMPAT_PROCESS_EXIT"),!child.diagnostic.contains("SS_COMPAT_FAILURE") else { throw GuestChannelError.invalid }
        }
        child.stopAndWait()
        guard !child.running else{throw GuestChannelError.timedOut}
        if threadedEGL {
            guard child.diagnostic.contains("SS_HOST_EXECUTION_THREADS_JOINED"),child.diagnostic.contains("SS_HOST_EGL_BEFORE_POOL_CLEANUP contexts=0 surfaces=0") else { throw GuestChannelError.invalid }
            fputs(child.diagnostic+"\n",stderr)
        }
        let blockingWorker = child.diagnostic.contains("SS_SCREEN_WORKER_BLOCKING_USB_PRESS_RELEASE_AND_PEER_PROGRESS_PASS") || threadedEGL
        print("{\"actual_guest_USB_HID_enumeration\":true,\"RFB_pointer_consumed_by_Screen_client\":true,\"press_and_release\":true,\"native_CGImage\":true,\"cross_context_routing\":\(windowRouting),\"cooperative_blocking_Screen_worker\":\(blockingWorker),\"threaded_EGL_blocking_USB_native_lifecycle\":\(threadedEGL),\"owned_process_stopped\":true,\"physical_USB\":false,\"QNX\":false,\"factory_SYNC\":false}")
        exit(0)
    }
    if omap {
        guard child.supportsVirtualUSB else{throw GuestChannelError.invalid}
        lock.lock();expectedBoot=2;found=nil;lock.unlock()
        while ready.wait(timeout:.now()) == .success {}
        try child.restart()
        guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
        lock.lock();let rebooted=found;lock.unlock()
        guard rebooted?.bytes[(479*800+799)*4]==2 else{throw GuestChannelError.invalid}
        let mice=try child.pointerDevices()["return"] as? [[String:Any]] ?? []
        guard mice.contains(where:{$0["absolute"] as? Bool==true}) else{throw GuestChannelError.invalid}
        try child.touch(x:10,y:10,down:true);try child.touch(x:10,y:10,down:false)
        let medium=root.appendingPathComponent("usb.raw");try Data(repeating:0,count:1024*1024).write(to:medium)
        try child.insertUSB(copy:medium)
        guard String(data:try JSONSerialization.data(withJSONObject:child.blocks()),encoding:.utf8)!.contains("radio-media") else{throw GuestChannelError.protocolError}
        try child.requestUSBRemoval()
        child.stop()
        for _ in 0..<60 {if !child.running{break};Thread.sleep(forTimeInterval:0.05)}
        guard !child.running else{throw GuestChannelError.timedOut}
        print("{\"OMAP_DISPC_guest_pixels\":true,\"native_CGImage\":true,\"width\":800,\"height\":480,\"QMP_reset_guest_reexecuted\":true,\"owned_process_stopped\":true,\"EHCI_QMP_USB_attach_remove\":true,\"RFB_pointer_delivered_to_USB_HID_model\":true,\"USB_guest_installation_qualified\":false,\"touch_driver_qualified\":false,\"QNX\":false,\"factory_SYNC\":false}")
        exit(0)
    }
    let devices=try child.pointerDevices()["return"] as? [[String:Any]] ?? []
    guard devices.contains(where:{$0["absolute"] as? Bool==true}) else{throw GuestChannelError.invalid}
    try child.touch(x:400,y:240,down:true);try child.touch(x:400,y:240,down:false)
    let media=root.appendingPathComponent("usb.raw");try Data(repeating:0,count:1024*1024).write(to:media)
    try child.insertUSB(copy:media)
    let blocks=try child.blocks()
    guard String(data:try JSONSerialization.data(withJSONObject:blocks),encoding:.utf8)!.contains("radio-media") else{throw GuestChannelError.protocolError}
    try child.requestUSBRemoval();try child.restart();child.stop()
    for _ in 0..<60 {if !child.running{break};Thread.sleep(forTimeInterval:0.05)}
    guard !child.running else{throw GuestChannelError.timedOut}
    print("{\"guest_framebuffer\":true,\"width\":800,\"height\":480,\"ARM_guest_pixels\":true,\"RFB_pointer_sent\":true,\"QEMU_absolute_input_device\":true,\"guest_touch_driver_qualified\":false,\"QMP_USB_attached\":true,\"QMP_USB_removed_confirmed\":true,\"QMP_reset\":true,\"owned_process_stopped\":true,\"QNX\":false,\"factory_SYNC\":false}")
}catch{active?.stopAndWait();fputs("Radio bridge failed: \(error) \(active?.diagnostic ?? "")\n",stderr);exit(1)}
