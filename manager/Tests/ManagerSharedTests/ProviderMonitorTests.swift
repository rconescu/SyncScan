import XCTest
@testable import ManagerShared

final class ProviderMonitorTests: XCTestCase {
    @MainActor func testCreatesInboxAndObservesNestedDownloadCompletion() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("SyncScan-Provider-" + UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: root) }
        let inbox = root.appendingPathComponent("provider-inbox")
        let observed = expectation(description: "Native recursive provider event")
        let extended = expectation(description: "Content write without directory replacement")
        let replaced = expectation(description: "Atomic package replacement")
        let replacementExtended = expectation(description: "Content write after inode replacement")
        observed.assertForOverFulfill = false
        extended.assertForOverFulfill = false; replaced.assertForOverFulfill = false; replacementExtended.assertForOverFulfill = false
        var phase = 0
        let monitor = try ProviderMonitor(directory: inbox, debounce: 0.1) {
            [observed, extended, replaced, replacementExtended][phase].fulfill()
        }
        XCTAssertTrue(FileManager.default.fileExists(atPath: inbox.path))
        let nested = inbox.appendingPathComponent("official/SyncMyRide")
        try FileManager.default.createDirectory(at: nested, withIntermediateDirectories: true)
        let file = nested.appendingPathComponent("fixture.tar.gz")
        try Data("inert package fixture".utf8).write(to: file, options: .atomic)
        await fulfillment(of: [observed], timeout: 10)
        phase = 1
        let firstHandle = try FileHandle(forWritingTo: file)
        try firstHandle.seekToEnd(); try firstHandle.write(contentsOf: Data(" completed".utf8)); try firstHandle.close()
        await fulfillment(of: [extended], timeout: 10)
        phase = 2
        try Data("replacement".utf8).write(to: file, options: .atomic)
        await fulfillment(of: [replaced], timeout: 10)
        phase = 3
        let replacementHandle = try FileHandle(forWritingTo: file)
        try replacementHandle.seekToEnd(); try replacementHandle.write(contentsOf: Data(" completed".utf8)); try replacementHandle.close()
        await fulfillment(of: [replacementExtended], timeout: 10)
        monitor.stop()
    }

    @MainActor func testEventBurstDebouncesAndStopCancelsPendingCallback() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: root) }
        let observed = expectation(description: "Debounced event")
        var calls = 0
        let monitor = try ProviderMonitor(directory: root, debounce: 0.1) { calls += 1; observed.fulfill() }
        for _ in 0..<20 { monitor.directoryChanged() }
        await fulfillment(of: [observed], timeout: 3)
        XCTAssertEqual(calls, 1)
        monitor.directoryChanged(); monitor.stop(); monitor.directoryChanged()
        try await Task.sleep(nanoseconds: 250_000_000)
        XCTAssertEqual(calls, 1)
    }

    @MainActor func testLinkedInboxIsRejected() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: root) }
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        let destination = root.appendingPathComponent("outside")
        try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
        let inbox = root.appendingPathComponent("provider-inbox")
        try FileManager.default.createSymbolicLink(at: inbox, withDestinationURL: destination)
        XCTAssertThrowsError(try ProviderMonitor(directory: inbox) {})
    }
}
