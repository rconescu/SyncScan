import XCTest
import AppKit
@testable import RadioEmulation
final class RadioTests:XCTestCase {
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
}
