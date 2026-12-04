import XCTest
@testable import ManagerShared

final class ApplicationInstanceTests:XCTestCase {
    @MainActor func testDuplicateOwnershipAndRelease() throws {
        let root=FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at:root) }
        var first:ApplicationInstance?=try ApplicationInstance(home:root,name:"test")
        XCTAssertNotNil(first);XCTAssertThrowsError(try ApplicationInstance(home:root,name:"test"))
        first=nil
        XCTAssertNoThrow(try ApplicationInstance(home:root,name:"test"))
    }
}
