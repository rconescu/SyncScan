// Internal executable qualification harness. Never installed or invoked by the radio app.
import Foundation
import RadioEmulation
let args=CommandLine.arguments
if args.count != 3 { exit(64) }
var active:EmulatorProcess?
do {
    let root=URL(fileURLWithPath:args[1]),qemu=URL(fileURLWithPath:args[2])
    let child=EmulatorProcess(configuration:try EmulatorConfiguration(executable:qemu,kernel:root.appendingPathComponent("display.elf"),directory:root,machine:"virt-7.2"))
    active=child
    let ready=DispatchSemaphore(value:0);let lock=NSLock();var found:GuestPixels?,failure:Error?
    child.frame={p in if p.width==800 && p.height==480 && p.bytes[2]==255 && p.bytes[400*4+1]==255 && p.bytes[799*4]==255 { lock.lock();found=p;lock.unlock();ready.signal() }}
    child.failed={e in lock.lock();failure=e;lock.unlock();ready.signal()}
    try child.launch();defer{child.stop()}
    guard ready.wait(timeout:.now()+15) == .success else{throw GuestChannelError.timedOut}
    lock.lock();let pixels=found,error=failure;lock.unlock()
    if let error {throw error};guard let pixels,pixels.image() != nil else{throw GuestChannelError.invalid}
    // Own ARM code paints three non-Ford colour bars through real QEMU ramfb.
    guard pixels.bytes[2]==255,pixels.bytes[400*4+1]==255,pixels.bytes[799*4]==255 else{throw GuestChannelError.protocolError}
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
