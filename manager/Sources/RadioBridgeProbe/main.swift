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
let sdl = args.count == 4 && args[3] == "--sdl-software"
let productionInput = args.count == 4 && args[3] == "--production-input"
let production = args.count == 4 && (args[3] == "--production-software" || productionInput)
let windowRouting = args.count == 4 && args[3] == "--window-routing"
let usbInput = args.count == 4 && (args[3] == "--usb-input" || windowRouting)
let omap = args.count == 4 && (args[3] == "--omap-dispc" || sdl || production || usbInput)
var active:EmulatorProcess?
do {
    let root=URL(fileURLWithPath:args[1]),qemu=URL(fileURLWithPath:args[2])
    let child=EmulatorProcess(configuration:try EmulatorConfiguration(executable:qemu,kernel:root.appendingPathComponent("display.elf"),directory:root,machine:omap ? "syncscan-omap5-components" : "virt-7.2"))
    active=child
    let ready=DispatchSemaphore(value:0);let lock=NSLock();var found:GuestPixels?,failure:Error?;var expectedBoot:UInt8=1;var observedFrames=0;var previousNotice:Data?
    child.frame={p in
        lock.lock();defer{lock.unlock()}
        if omap && observedFrames<3 {fputs("Actual DISPC frame \(p.width)x\(p.height): \(Array(p.bytes.prefix(4))) last=\(Array(p.bytes.suffix(4)))\n",stderr);observedFrames+=1}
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
    try child.launch();defer{child.stop()}
    guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
    lock.lock();let pixels=found,error=failure;lock.unlock()
    if let error {throw error};guard let pixels,pixels.image() != nil else{throw GuestChannelError.invalid}
    if sdl || production {
        if productionInput {
            let deadline=Date().addingTimeInterval(5)
            while !child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") && Date()<deadline {Thread.sleep(forTimeInterval:0.02)}
            guard child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") else{fputs("CPU: \((try? child.engineeringCPUState()) ?? "unavailable")\n",stderr);throw GuestChannelError.timedOut}
            lock.lock();previousNotice=pixels.bytes.subdata(in:366*800*4..<409*800*4);found=nil;lock.unlock()
            while ready.wait(timeout:.now()) == .success {}
            try child.touch(x:598,y:440,down:true);Thread.sleep(forTimeInterval:0.15);try child.touch(x:598,y:440,down:false)
            guard ready.wait(timeout:.now()+3) == .success else{throw GuestChannelError.timedOut}
            let actionDeadline=Date().addingTimeInterval(1)
            while !child.diagnostic.contains("SS_NATIVE_GRAPHICS_ACTION action=204 result=1 menu=4 simulated=0") && Date()<actionDeadline {Thread.sleep(forTimeInterval:0.02)}
            guard child.diagnostic.contains("SS_NATIVE_GRAPHICS_ACTION action=204 result=1 menu=4 simulated=0") else{throw GuestChannelError.invalid}
        }
        child.stop()
        for _ in 0..<60 {if !child.running{break};Thread.sleep(forTimeInterval:0.05)}
        guard !child.running else{throw GuestChannelError.timedOut}
        print("{\"actual_SDL_guest_pixels\":true,\"production_SyncScan\":\(production),\"native_CGImage\":true,\"width\":800,\"height\":480,\"owned_process_stopped\":true,\"QNX\":false,\"factory_SYNC\":false,\"touch_consumed\":\(productionInput)}")
        exit(0)
    }
    // Own ARM code paints three non-Ford colour bars through real QEMU ramfb.
    guard pixels.bytes[2]==255,pixels.bytes[400*4+1]==255,pixels.bytes[799*4]==255 else{throw GuestChannelError.protocolError}
    if usbInput {
        lock.lock();expectedBoot=0x77;found=nil;lock.unlock()
        while ready.wait(timeout:.now()) == .success {}
        let enumerationDeadline=Date().addingTimeInterval(5)
        while !child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") && Date()<enumerationDeadline {Thread.sleep(forTimeInterval:0.02)}
        guard child.diagnostic.contains("SS_USB_ACTUAL_TABLET_ENUMERATED") else{fputs("Actual CPU state: \((try? child.engineeringCPUState()) ?? "unavailable")\n",stderr);throw GuestChannelError.timedOut}
        try child.touch(x:400,y:240,down:true);Thread.sleep(forTimeInterval:0.15)
        try child.touch(x:400,y:240,down:false)
        guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
        lock.lock();let consumed=found;lock.unlock()
        guard consumed?.bytes[(479*800+799)*4]==0x77 else{throw GuestChannelError.invalid}
        // Frame proof and UART proof must agree; the model receiving input alone
        // does not qualify guest consumption.
        guard child.diagnostic.contains(windowRouting ? "SS_SCREEN_ROUTED_USB_PRESS_RELEASE" : "SS_SCREEN_ACTUAL_USB_PRESS_RELEASE_CONSUMED") else{throw GuestChannelError.invalid}
        child.stop();for _ in 0..<60 {if !child.running{break};Thread.sleep(forTimeInterval:0.05)}
        guard !child.running else{throw GuestChannelError.timedOut}
        print("{\"actual_guest_USB_HID_enumeration\":true,\"RFB_pointer_consumed_by_Screen_client\":true,\"press_and_release\":true,\"native_CGImage\":true,\"cross_context_routing\":\(windowRouting),\"owned_process_stopped\":true,\"physical_USB\":false,\"QNX\":false,\"factory_SYNC\":false}")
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
}catch{Thread.sleep(forTimeInterval:0.15);fputs("Radio bridge failed: \(error) \(active?.diagnostic ?? "")\n",stderr);exit(1)}
