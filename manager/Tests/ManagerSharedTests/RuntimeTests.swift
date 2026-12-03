import XCTest
import CryptoKit
@testable import ManagerShared

final class RuntimeTests: XCTestCase {
    func testBundledIntegrityDetectsCorruptionAndTraversal() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: root) }
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        let data = Data("verified component".utf8)
        let file = root.appendingPathComponent("component.txt")
        try data.write(to: file)
        let sha = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        try JSONSerialization.data(withJSONObject: ["component.txt": sha]).write(to: root.appendingPathComponent("components.json"))
        let runtime = try Runtime(resources: root, home: root.appendingPathComponent("support"), repository: root)
        XCTAssertEqual(try runtime.verify(), 1)
        try Data("corrupt".utf8).write(to: file)
        XCTAssertThrowsError(try runtime.verify())
        try JSONSerialization.data(withJSONObject: ["../outside": sha]).write(to: root.appendingPathComponent("components.json"))
        XCTAssertThrowsError(try runtime.verify())
    }
    func testBackgroundAndForegroundUseSameApplicationSupport() throws {
        let first = try Runtime()
        let second = try Runtime()
        XCTAssertEqual(first.home, second.home)
        XCTAssertEqual(first.repository.lastPathComponent, "SyncScan")
    }
    func testBoundedJSONResponseShape() {
        XCTAssertEqual(dictionary(Data("{\"ok\":true}".utf8))["ok"] as? Bool, true)
        XCTAssertTrue(dictionary(Data("[]".utf8)).isEmpty)
    }
}
