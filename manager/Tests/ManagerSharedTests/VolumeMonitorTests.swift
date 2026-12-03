import XCTest
import Foundation
@testable import ManagerShared

final class VolumeMonitorTests: XCTestCase {
    private func command(_ args: [String]) throws -> Data {
        let process = Process(), output = Pipe(), errors = Pipe()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/hdiutil")
        process.arguments = args; process.standardInput = FileHandle.nullDevice; process.standardOutput = output; process.standardError = errors
        try process.run()
        let data = output.fileHandleForReading.readDataToEndOfFile()
        let failure = errors.fileHandleForReading.readDataToEndOfFile()
        process.waitUntilExit()
        guard process.terminationStatus == 0 else { throw ManagerError.message(String(decoding: failure, as: UTF8.self)) }
        return data
    }

    @MainActor func testDisposableImageInsertionAndRemovalEvents() async throws {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent("SyncScan-DA-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: folder) }
        let image = folder.appendingPathComponent("owned-test.dmg")
        let name = "SSM" + UUID().uuidString.prefix(8)
        _ = try await Task.detached { try self.command(["create", "-size", "64m", "-fs", "HFS+", "-layout", "SPUD", "-volname", String(name), image.path]) }.value
        let appeared = expectation(description: "Disk Arbitration insertion")
        let disappeared = expectation(description: "Disk Arbitration removal")
        appeared.assertForOverFulfill = false; disappeared.assertForOverFulfill = false
        let monitor = VolumeMonitor(includeAllMedia: true, observed: { event in
            if event == "appeared:" + name { appeared.fulfill() }
            if event == "disappeared:" + name { disappeared.fulfill() }
        }, changed: {})
        let raw = try await Task.detached { try self.command(["attach", "-nobrowse", "-plist", image.path]) }.value
        let plist = try XCTUnwrap(PropertyListSerialization.propertyList(from: raw, format: nil) as? [String: Any])
        let entities = try XCTUnwrap(plist["system-entities"] as? [[String: Any]])
        let device = try XCTUnwrap(entities.first?["dev-entry"] as? String)
        // Detach is restricted to the device returned for our newly created image.
        var attached = true
        defer { if attached { _ = try? command(["detach", device]) } }
        await fulfillment(of: [appeared], timeout: 15)
        _ = try await Task.detached { try self.command(["detach", device]) }.value
        attached = false
        await fulfillment(of: [disappeared], timeout: 15)
        withExtendedLifetime(monitor) {}
    }
}
