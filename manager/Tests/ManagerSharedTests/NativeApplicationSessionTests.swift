import XCTest
@testable import ManagerShared
final class NativeApplicationSessionTests: XCTestCase {
    @MainActor func testLateLaunchCannotSurviveSelectionOrShutdown() async {
        let session = NativeApplicationSession()
        let old = session.beginLaunchRequest()
        await Task.yield() // context retrieval can release the MainActor
        let current = session.beginLaunchRequest()
        XCTAssertFalse(session.isCurrentLaunchRequest(old))
        XCTAssertTrue(session.isCurrentLaunchRequest(current))
        session.stop()
        XCTAssertFalse(session.isCurrentLaunchRequest(current))
        XCTAssertFalse(session.running)
    }
    @MainActor func testReferenceAndObservedRadioStaySeparate() throws {
        let state = URL(fileURLWithPath:"/private/tmp/owned-state")
        let reference = try NativeApplicationSession.arguments(profile:nil,apimOnly:false,context:nil,state:state)
        XCTAssertTrue(reference.contains("--simulate"));XCTAssertTrue(reference.contains("sim-f150-2016"));XCTAssertTrue(reference.contains("--owned"))
        let id="00000000-0000-4000-8000-000000000001"
        let context:[String:Any] = ["partitions":[["mount":"/fs/rwdata","total_bytes":1200000000,"available_bytes":800000000]]]
        let radio = try NativeApplicationSession.arguments(profile:id,apimOnly:true,context:context,state:state)
        XCTAssertTrue(radio.contains("radio-only"));XCTAssertTrue(radio.contains("1200000000"));XCTAssertFalse(radio.contains(id))
        XCTAssertThrowsError(try NativeApplicationSession.arguments(profile:id,apimOnly:false,context:context,state:state))
        XCTAssertThrowsError(try NativeApplicationSession.arguments(profile:id,apimOnly:true,context:nil,state:state))
        XCTAssertThrowsError(try NativeApplicationSession.arguments(profile:"../other",apimOnly:true,context:context,state:state))
    }
    @MainActor func testInvalidAndAmbiguousStorageIsNeverInvented() throws {
        let state = URL(fileURLWithPath:"/private/tmp/owned-state")
        let invalid:[String:Any] = ["partitions":[["mount":"/fs/rwdata","total_bytes":100,"available_bytes":200]]]
        XCTAssertThrowsError(try NativeApplicationSession.arguments(profile:nil,apimOnly:true,context:invalid,state:state))
        let repeated:[String:Any] = ["partitions":[["mount":"/fs/rwdata","total_bytes":100,"available_bytes":20],["mount":"/fs/rwdata","total_bytes":100,"available_bytes":30]]]
        let args = try NativeApplicationSession.arguments(profile:nil,apimOnly:true,context:repeated,state:state)
        XCTAssertFalse(args.contains("--observed-storage"))
    }
}
