import Foundation
import DiskArbitration
import IOKit

// Metadata only. Never open a raw device (diskutil's low-level-format probe can
// block when invoked from a GUI application), mount, erase, or authorize writes.
let args=CommandLine.arguments
func fail(_ message:String) -> Never { FileHandle.standardError.write(Data(message.utf8)); exit(1) }
func physicalUSB(_ media:io_registry_entry_t) -> Bool {
    var current=media;IOObjectRetain(current)
    for _ in 0..<32 {
        if IOObjectConformsTo(current,"IOUSBHostDevice") != 0 || IOObjectConformsTo(current,"IOUSBDevice") != 0 { IOObjectRelease(current);return true }
        var parent:io_registry_entry_t=0
        let code=IORegistryEntryGetParentEntry(current,kIOServicePlane,&parent)
        IOObjectRelease(current)
        if code != KERN_SUCCESS { return false }
        current=parent
    }
    IOObjectRelease(current);return false
}
guard args.count==2,let session=DASessionCreate(kCFAllocatorDefault) else { fail("Disk Arbitration unavailable") }
if args[1]=="list" {
    var iterator:io_iterator_t=0
    guard IOServiceGetMatchingServices(kIOMainPortDefault,IOServiceMatching("IOMedia"),&iterator)==KERN_SUCCESS else { fail("USB inventory unavailable") }
    defer { IOObjectRelease(iterator) }
    var devices:[String]=[]
    while case let media=IOIteratorNext(iterator),media != 0 {
        defer { IOObjectRelease(media) }
        guard IORegistryEntryCreateCFProperty(media,"Whole" as CFString,kCFAllocatorDefault,0)?.takeRetainedValue() as? Bool == true,
              physicalUSB(media),let disk=DADiskCreateFromIOMedia(kCFAllocatorDefault,session,media),
              let description=DADiskCopyDescription(disk) as? [String:Any],
              description[kDADiskDescriptionDeviceInternalKey as String] as? Bool == false,
              let name=DADiskGetBSDName(disk) else { continue }
        devices.append(String(cString:name))
        if devices.count>128 { fail("USB inventory limit exceeded") }
    }
    FileHandle.standardOutput.write(try JSONSerialization.data(withJSONObject:["devices":devices.sorted(),"source":"IOKit physical USB ancestry"]))
    exit(0)
}
guard args[1].range(of:"^disk[0-9]+(s[0-9]+)*$",options:.regularExpression) != nil,
      let disk=DADiskCreateFromBSDName(kCFAllocatorDefault,session,"/dev/"+args[1]),
      let description=DADiskCopyDescription(disk) as? [String:Any] else { fail("Disk Arbitration metadata unavailable") }
let media=DADiskCopyIOMedia(disk)
guard media != 0 else { fail("Disk registry identity unavailable") }
defer { IOObjectRelease(media) }
func value(_ key:CFString) -> Any? { description[key as String] }
var result:[String:Any] = ["DeviceIdentifier":args[1]]
result["PhysicalUSB"]=physicalUSB(media)
for (key,source) in [
    ("Internal",kDADiskDescriptionDeviceInternalKey), ("BusProtocol",kDADiskDescriptionDeviceProtocolKey),
    ("MediaName",kDADiskDescriptionMediaNameKey), ("TotalSize",kDADiskDescriptionMediaSizeKey),
    ("Writable",kDADiskDescriptionMediaWritableKey), ("Ejectable",kDADiskDescriptionMediaEjectableKey),
    ("Removable",kDADiskDescriptionMediaRemovableKey), ("Content",kDADiskDescriptionMediaContentKey),
    ("DeviceTreePath",kDADiskDescriptionDevicePathKey), ("Model",kDADiskDescriptionDeviceModelKey),
    ("Manufacturer",kDADiskDescriptionDeviceVendorKey), ("VolumeName",kDADiskDescriptionVolumeNameKey),
    ("FilesystemType",kDADiskDescriptionVolumeKindKey), ("FilesystemName",kDADiskDescriptionVolumeTypeKey)] {
    if let v=value(source) { result[key]=v }
}
if let whole=DADiskCopyWholeDisk(disk),let p=DADiskGetBSDName(whole) { result["ParentWholeDisk"]=String(cString:p) }
if let uuid=value(kDADiskDescriptionVolumeUUIDKey) { result["VolumeUUID"]=CFUUIDCreateString(nil,(uuid as! CFUUID)) as String }
if let mount=value(kDADiskDescriptionVolumePathKey) as? URL {
    result["MountPoint"]=mount.path
    var flags=statfs()
    if statfs(mount.path,&flags)==0 {
        result["VolumeFreeSpace"]=UInt64(flags.f_bavail)*UInt64(flags.f_bsize)
        result["WritableVolume"]=(flags.f_flags & UInt32(MNT_RDONLY))==0
    }
}
if result["BusProtocol"] as? String == "Disk Image" { result["VirtualOrPhysical"]="Virtual" }
var registry:UInt64=0
if IORegistryEntryGetRegistryEntryID(media,&registry)==KERN_SUCCESS { result["RegistryID"]=registry }
let bytes=try JSONSerialization.data(withJSONObject:result,options:[.sortedKeys])
FileHandle.standardOutput.write(bytes)
