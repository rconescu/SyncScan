import Foundation
import Darwin

/// Bounded native process diagnostics, never an APIM or private-data log collector.
public final class DiagnosticLog: @unchecked Sendable {
    private let lock = NSLock()
    private let root: URL
    private let name: String
    private let maximum: Int
    public init(root: URL, name: String, maximum: Int = 32768) throws {
        guard !name.contains("/"), name.hasSuffix(".log"), (1024...65536).contains(maximum) else { throw ManagerError.message("Invalid diagnostic log policy") }
        self.root = root; self.name = name; self.maximum = maximum
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
    }
    public func append(_ incoming: Data) throws {
        lock.lock(); defer { lock.unlock() }
        let data = incoming.prefix(min(2048, maximum))
        let file = root.appendingPathComponent(name)
        let manager = FileManager.default
        for suffix in ["", ".1", ".2"] {
            let candidate = root.appendingPathComponent(name + suffix)
            if (try? candidate.resourceValues(forKeys: [.isSymbolicLinkKey]).isSymbolicLink) == true { throw ManagerError.message("Symlinked diagnostic log is protected") }
        }
        let size = (try? manager.attributesOfItem(atPath: file.path)[.size] as? NSNumber)?.intValue ?? 0
        if size + data.count > maximum {
            let oldest = root.appendingPathComponent(name + ".2")
            if manager.fileExists(atPath: oldest.path) { try manager.removeItem(at: oldest) }
            let previous = root.appendingPathComponent(name + ".1")
            if manager.fileExists(atPath: previous.path) { try manager.moveItem(at: previous, to: oldest) }
            if manager.fileExists(atPath: file.path) { try manager.moveItem(at: file, to: previous) }
        }
        let descriptor = Darwin.open(file.path, O_WRONLY | O_CREAT | O_APPEND | O_NOFOLLOW, S_IRUSR | S_IWUSR)
        guard descriptor >= 0 else { throw ManagerError.message("Diagnostic storage is unavailable") }
        defer { Darwin.close(descriptor) }
        try data.withUnsafeBytes { bytes in
            guard Darwin.write(descriptor, bytes.baseAddress, data.count) == data.count else { throw ManagerError.message("Diagnostic write stopped") }
        }
    }
}
