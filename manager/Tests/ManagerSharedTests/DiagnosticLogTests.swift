import XCTest
@testable import ManagerShared
final class DiagnosticLogTests: XCTestCase {
    func testBoundedNativeProcessOutputAndRotation() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: root) }
        let log = try DiagnosticLog(root: root, name: "fixture.log", maximum: 1024)
        for _ in 0..<1000 { try log.append(Data(repeating: 65, count: 4096)) }
        let files = try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: [.fileSizeKey])
        XCTAssertEqual(files.count, 3)
        for file in files { XCTAssertLessThanOrEqual(try file.resourceValues(forKeys: [.fileSizeKey]).fileSize!, 1024) }
    }
    func testSymlinkedLogNeverOverwritesTarget() throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: root) }
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        let target = root.appendingPathComponent("protected")
        try Data("keep".utf8).write(to: target)
        try FileManager.default.createSymbolicLink(at: root.appendingPathComponent("fixture.log"), withDestinationURL: target)
        let log = try DiagnosticLog(root: root, name: "fixture.log")
        XCTAssertThrowsError(try log.append(Data("bad".utf8)))
        XCTAssertEqual(try Data(contentsOf: target), Data("keep".utf8))
    }
}
