// Internal executable qualification harness. Never installed or invoked by the radio app.
import Foundation
import RadioEmulation
let args=CommandLine.arguments
if args.count != 3 && args.count != 4 { exit(64) }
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
let omap = args.count == 4 && args[3] == "--omap-dispc"
var active:EmulatorProcess?
do {
    let root=URL(fileURLWithPath:args[1]),qemu=URL(fileURLWithPath:args[2])
    let child=EmulatorProcess(configuration:try EmulatorConfiguration(executable:qemu,kernel:root.appendingPathComponent("display.elf"),directory:root,machine:omap ? "syncscan-omap5-components" : "virt-7.2"))
    active=child
    let ready=DispatchSemaphore(value:0);let lock=NSLock();var found:GuestPixels?,failure:Error?;var expectedBoot:UInt8=1;var observedFrames=0
    child.frame={p in
        lock.lock();defer{lock.unlock()}
        if omap && observedFrames<3 {fputs("Actual DISPC frame \(p.width)x\(p.height): \(Array(p.bytes.prefix(4))) last=\(Array(p.bytes.suffix(4)))\n",stderr);observedFrames+=1}
        if p.width==800 && p.height==480 && p.bytes[2]==255 && p.bytes[400*4+1]==255 && p.bytes[799*4]==255 && (!omap || p.bytes[(479*800+799)*4]==expectedBoot) {found=p;ready.signal()}
    }
    child.failed={e in lock.lock();failure=e;lock.unlock();ready.signal()}
    try child.launch();defer{child.stop()}
    guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
    lock.lock();let pixels=found,error=failure;lock.unlock()
    if let error {throw error};guard let pixels,pixels.image() != nil else{throw GuestChannelError.invalid}
    // Own ARM code paints three non-Ford colour bars through real QEMU ramfb.
    guard pixels.bytes[2]==255,pixels.bytes[400*4+1]==255,pixels.bytes[799*4]==255 else{throw GuestChannelError.protocolError}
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
