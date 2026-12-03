import XCTest
@testable import ManagerShared
final class SimulatorCoordinatorTests: XCTestCase {
    @MainActor func testOnlyOwnedLoopbackOriginCanNavigateOrConfirm() {
        let origin = URL(string: "http://127.0.0.1:18001/")!
        XCTAssertTrue(SimulatorCoordinator.trusted(URL(string: "http://127.0.0.1:18001/api/state"), origin: origin))
        for other in ["https://example.com", "http://127.0.0.1:18002/", "file:///tmp/code", "javascript:alert(1)", "http://user@127.0.0.1:18001/"] {
            XCTAssertFalse(SimulatorCoordinator.trusted(URL(string: other), origin: origin))
        }
        XCTAssertFalse(SimulatorCoordinator.trusted(nil, origin: origin))
    }
    @MainActor func testRestartDoesNotTrustPreviousSessionPort() {
        let next = URL(string: "http://127.0.0.1:18002/")!
        XCTAssertFalse(SimulatorCoordinator.trusted(URL(string: "http://127.0.0.1:18001/"), origin: next))
        XCTAssertTrue(SimulatorCoordinator.trusted(next, origin: next))
    }
}
