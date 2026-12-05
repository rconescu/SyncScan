import XCTest
import AppKit
@testable import RadioEmulation
final class RadioTests:XCTestCase {
    func testPrivateControlSocketsRemainShortAndPreserveUnexpectedFiles()throws {
        let directory=try GuestSocketDirectory()
        XCTAssertLessThan(directory.url.appendingPathComponent("qmp.sock").path.utf8.count,104)
        let unexpected=directory.url.appendingPathComponent("rfb.sock")
        try Data("owned test file must be preserved".utf8).write(to:unexpected)
        directory.cleanup();XCTAssertTrue(FileManager.default.fileExists(atPath:unexpected.path))
        try FileManager.default.removeItem(at:unexpected);directory.cleanup()
        XCTAssertFalse(FileManager.default.fileExists(atPath:directory.url.path))
    }
    @MainActor func testMissingEnvironmentNeverStartsAnythingOrClaimsBoot() {
        let radio=RadioSession();XCTAssertEqual(radio.power,.off)
        radio.start();XCTAssertEqual(radio.power,.failed);XCTAssertEqual(radio.failure,"A required operating environment is unavailable.")
        radio.restart();XCTAssertEqual(radio.power,.failed)
        radio.stop();XCTAssertEqual(radio.power,.off);XCTAssertTrue(radio.failure.isEmpty)
    }
    func testDisplayScalingAndTouchExcludesLetterboxing() {
        let b=NSRect(x:0,y:0,width:1000,height:800),r=GuestDisplay.contentRect(in:b)
        XCTAssertEqual(r.width,1000);XCTAssertEqual(r.height,600);XCTAssertEqual(r.minY,100)
        XCTAssertNil(GuestDisplay.point(NSPoint(x:20,y:20),in:b))
        let p=GuestDisplay.point(NSPoint(x:500,y:400),in:b)
        XCTAssertEqual(p?.0,400);XCTAssertEqual(p?.1,240)
        XCTAssertEqual(GuestDisplay.point(NSPoint(x:999.9,y:699.9),in:b)?.0,799)
        XCTAssertNil(GuestDisplay.point(NSPoint(x:1000,y:700),in:b))
    }
    func testFramebufferLimitsAndPhysicalDeviceRefusal() {
        XCTAssertTrue(GuestFramebuffer.validSize(800,480));XCTAssertFalse(GuestFramebuffer.validSize(0,480));XCTAssertFalse(GuestFramebuffer.validSize(65535,65535))
        XCTAssertThrowsError(try EmulatorConfiguration(executable:URL(fileURLWithPath:"/usr/bin/true"),kernel:URL(fileURLWithPath:"/dev/disk0"),directory:URL(fileURLWithPath:"/tmp"),machine:"virt-7.2"))
        XCTAssertThrowsError(try UnixChannel(path:"/dev/disk0"))
    }
    func testOwnedGuestMediaCannotSelectAnotherFileOrPhysicalDisk()throws {
        let root=FileManager.default.temporaryDirectory.appendingPathComponent("radio-media-"+UUID().uuidString).resolvingSymlinksInPath()
        try FileManager.default.createDirectory(at:root,withIntermediateDirectories:true)
        defer{try? FileManager.default.removeItem(at:root)}
        let kernel=root.appendingPathComponent("own.elf");try Data([1]).write(to:kernel)
        let executable=URL(fileURLWithPath:"/opt/local/bin/qemu-system-arm"),media=root.appendingPathComponent("owned-emmc.raw")
        XCTAssertThrowsError(try EmulatorConfiguration(executable:executable,kernel:kernel,directory:root,machine:"syncscan-omap5-components",ownedMedia:URL(fileURLWithPath:"/dev/disk0")))
        FileManager.default.createFile(atPath:media.path,contents:nil)
        let handle=try FileHandle(forWritingTo:media);try handle.truncate(atOffset:64*1024*1024);try handle.close()
        XCTAssertNoThrow(try EmulatorConfiguration(executable:executable,kernel:kernel,directory:root,machine:"syncscan-omap5-components",ownedMedia:media))
        let link=root.appendingPathComponent("other.raw");try FileManager.default.createSymbolicLink(at:link,withDestinationURL:media)
        XCTAssertThrowsError(try EmulatorConfiguration(executable:executable,kernel:kernel,directory:root,machine:"syncscan-omap5-components",ownedMedia:link))
    }
    func testUSBStagingFailurePreservesOriginalAndCleansOnlyItsCopy() throws {
        let root=FileManager.default.temporaryDirectory.appendingPathComponent("radio-stage-"+UUID().uuidString).resolvingSymlinksInPath()
        try FileManager.default.createDirectory(at:root,withIntermediateDirectories:true)
        defer{try? FileManager.default.removeItem(at:root)}
        let kernel=root.appendingPathComponent("own-kernel.elf"),source=root.appendingPathComponent("own-test.raw")
        try Data([1]).write(to:kernel);let bytes=Data(repeating:42,count:512);try bytes.write(to:source)
        let config=try EmulatorConfiguration(executable:URL(fileURLWithPath:"/opt/local/bin/qemu-system-arm"),kernel:kernel,directory:root,machine:"syncscan-omap5-components")
        let child=EmulatorProcess(configuration:config)
        XCTAssertTrue(child.supportsVirtualUSB)
        XCTAssertThrowsError(try child.stageAndInsertUSB(source:source))
        XCTAssertEqual(try Data(contentsOf:source),bytes)
        XCTAssertFalse(FileManager.default.fileExists(atPath:root.appendingPathComponent("inserted-usb.raw").path))
        XCTAssertFalse(child.running)
    }

    func testActualCowOverlayRejectsChangedBackingAndNeverChangesRawSource()throws {
        guard FileManager.default.isExecutableFile(atPath:"/opt/local/bin/qemu-img") || FileManager.default.isExecutableFile(atPath:"/opt/homebrew/bin/qemu-img") else{throw XCTSkip("Local QEMU image tool unavailable")}
        let root=URL(fileURLWithPath:"/private/tmp").appendingPathComponent("radio-cow-"+UUID().uuidString)
        try FileManager.default.createDirectory(at:root,withIntermediateDirectories:true)
        defer{try? FileManager.default.removeItem(at:root)}
        let source=root.appendingPathComponent("owned-emmc.raw"),profile=root.appendingPathComponent("image.sb")
        XCTAssertTrue(FileManager.default.createFile(atPath:source.path,contents:Data("immutable base".utf8)))
        let handle=try FileHandle(forWritingTo:source);try handle.truncate(atOffset:64*1024*1024);try handle.close()
        let original=try Data(contentsOf:source,options:.mappedIfSafe)
        let policy="(version 1)(deny default)(allow process* sysctl-read mach-lookup file-read*)(allow file-write* (literal \"/dev/null\") (subpath \""+root.path+"\"))"
        try policy.write(to:profile,atomically:true,encoding:.utf8)
        let overlay=try GuestDiskOverlay.prepare(source:source,root:root,profile:profile)
        XCTAssertEqual(try GuestDiskOverlay.prepare(source:source,root:root,profile:profile),overlay)
        let valid=try Data(contentsOf:overlay)
        var changed=valid;let offset=Int(GuestDiskOverlay.number(valid,8,8));changed[offset]=UInt8(ascii:"X")
        try changed.write(to:overlay);XCTAssertThrowsError(try GuestDiskOverlay.prepare(source:source,root:root,profile:profile))
        try valid.write(to:overlay);changed=valid;changed[79]=1
        try changed.write(to:overlay);XCTAssertThrowsError(try GuestDiskOverlay.validate(overlay))
        try FileManager.default.removeItem(at:overlay);try FileManager.default.createSymbolicLink(at:overlay,withDestinationURL:source)
        XCTAssertThrowsError(try GuestDiskOverlay.prepare(source:source,root:root,profile:profile))
        XCTAssertEqual(try Data(contentsOf:source),original)
    }

    func testSharedGraphicsRAMCannotOverwriteAnExistingFileOrUseAnUnreviewedBackend()throws {
        let root=URL(fileURLWithPath:"/private/tmp/ss-graphics-test-"+UUID().uuidString)
        try FileManager.default.createDirectory(at:root,withIntermediateDirectories:false)
        defer{try? FileManager.default.removeItem(at:root)}
        let kernel=root.appendingPathComponent("own.elf"),ram=root.appendingPathComponent("owned-graphics-ram.bin")
        try Data([1]).write(to:kernel);let original=Data("existing file must survive".utf8);try original.write(to:ram)
        let reviewed=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Caches/SyncScanEngineering/software-graphics/build/bridge/syncscan-graphics-bridge")
        XCTAssertThrowsError(try EmulatorConfiguration(executable:reviewed,kernel:kernel,directory:root,machine:"virt-7.2",sharedGraphicsRAM:true))
        XCTAssertThrowsError(try EmulatorConfiguration(executable:URL(fileURLWithPath:"/opt/local/bin/qemu-system-arm"),kernel:kernel,directory:root,machine:"syncscan-omap5-components",sharedGraphicsRAM:true))
        let config=try EmulatorConfiguration(executable:reviewed,kernel:kernel,directory:root,machine:"syncscan-omap5-components",sharedGraphicsRAM:true)
        let child=EmulatorProcess(configuration:config)
        XCTAssertThrowsError(try child.launch())
        XCTAssertEqual(try Data(contentsOf:ram),original);XCTAssertFalse(child.running);child.stopAndWait()
    }

    func testOwnedRAMCleanupAllowsRestartButPreservesReplacement()throws {
        let root=URL(fileURLWithPath:"/private/tmp/ss-ram-cleanup-"+UUID().uuidString)
        try FileManager.default.createDirectory(at:root,withIntermediateDirectories:false)
        defer{try? FileManager.default.removeItem(at:root)}
        let first=try GuestRAMImage(root:root)
        XCTAssertEqual(try first.url.resourceValues(forKeys:[.fileSizeKey]).fileSize,Int(GuestRAMImage.bytes))
        first.cleanup();XCTAssertFalse(FileManager.default.fileExists(atPath:first.url.path))
        let second=try GuestRAMImage(root:root);second.cleanup()
        let replacement=Data("replacement is not our RAM".utf8);try replacement.write(to:second.url)
        first.cleanup();second.cleanup();XCTAssertEqual(try Data(contentsOf:second.url),replacement)
    }

}
