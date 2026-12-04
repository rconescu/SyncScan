import XCTest
@testable import ManagerShared

final class WorkerDeadlineTests:XCTestCase {
    func testStalledOwnedProcessIsTerminatedWithoutClaimingCompletion() throws {
        let p=Process();p.executableURL=URL(fileURLWithPath:"/bin/sleep");p.arguments=["30"];try p.run()
        let deadline=WorkerDeadline(process:p,seconds:0.1)
        p.waitUntilExit();XCTAssertTrue(deadline.didExpire);XCTAssertNotEqual(p.terminationStatus,0)
        deadline.cancel()
    }
    func testSuccessfulCompletionCancelsDeadline() throws {
        let p=Process();p.executableURL=URL(fileURLWithPath:"/usr/bin/true");try p.run()
        let deadline=WorkerDeadline(process:p,seconds:1);p.waitUntilExit();deadline.cancel()
        XCTAssertFalse(deadline.didExpire);XCTAssertEqual(p.terminationStatus,0)
    }
}
