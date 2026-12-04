import Foundation
import CryptoKit
import AppKit

public enum ManagerError: LocalizedError {
    case message(String)
    public var errorDescription: String? { if case .message(let message) = self { return message }; return nil }
}

public struct Runtime: Sendable {
    public let resources: URL
    public let home: URL
    public let repository: URL
    public let qualificationOnly: Bool
    public var python: URL { resources.appendingPathComponent("runtime/python/bin/python3") }
    public var worker: URL { resources.appendingPathComponent("engine/tools/manager_worker.py") }

    public init(resources: URL? = nil, home: URL? = nil, repository: URL? = nil) throws {
        var resource = resources ?? Bundle.main.resourceURL!
        if !FileManager.default.fileExists(atPath: resource.appendingPathComponent("engine").path) {
            var ancestor = Bundle.main.bundleURL
            for _ in 0..<8 {
                ancestor.deleteLastPathComponent()
                let candidate = ancestor.appendingPathComponent("Contents/Resources")
                if FileManager.default.fileExists(atPath: candidate.appendingPathComponent("engine").path) { resource = candidate; break }
            }
        }
        self.resources = resource
        let arguments=CommandLine.arguments
        var qualification: URL?
        if let index=arguments.firstIndex(of:"--qualification-home"),index+1<arguments.count {
            let candidate=URL(fileURLWithPath:arguments[index+1]).resolvingSymlinksInPath()
            guard candidate.lastPathComponent.hasPrefix("SyncScan-UIQA-"),candidate.deletingLastPathComponent().path==FileManager.default.temporaryDirectory.resolvingSymlinksInPath().path else { throw ManagerError.message("Invalid isolated qualification home") }
            qualification=candidate
        }
        self.qualificationOnly=qualification != nil
        self.home = qualification ?? home ?? FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("SyncScan Manager", isDirectory: true)
        self.repository = qualification?.appendingPathComponent("repository") ?? repository ?? FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("git/SyncScan")
        try FileManager.default.createDirectory(at: self.home, withIntermediateDirectories: true)
    }

    public func verify() throws -> Int {
        let url = resources.appendingPathComponent("components.json")
        let manifest = try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: String] ?? [:]
        guard !manifest.isEmpty else { throw ManagerError.message("Application component manifest is missing. Use Repair in Settings.") }
        for (relative, expected) in manifest {
            guard !relative.hasPrefix("/"), !relative.split(separator: "/").contains("..") else { throw ManagerError.message("Invalid application component path") }
            let file = resources.appendingPathComponent(relative)
            let actual = SHA256.hash(data: try Data(contentsOf: file)).map { String(format: "%02x", $0) }.joined()
            guard actual == expected else { throw ManagerError.message("A bundled component failed verification: \(relative). Use Repair in Settings.") }
        }
        return manifest.count
    }

    public func run(_ request: [String: Any], job: URL? = nil) async throws -> Data {
        let input = try JSONSerialization.data(withJSONObject: request)
        let runtime = self
        let action=request["action"] as? String ?? ""
        return try await Task.detached(priority: .userInitiated) {
            _ = try runtime.verify()
            let process = Process()
            process.executableURL = runtime.python
            process.arguments = ["-I", "-B", runtime.worker.path, "--home", runtime.home.path, "--repository", runtime.repository.path] + (job.map { ["--job", $0.path] } ?? [])
            if runtime.qualificationOnly { process.arguments!.append("--qualification-image") }
            process.currentDirectoryURL = runtime.home
            process.environment = ["PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": FileManager.default.homeDirectoryForCurrentUser.path, "PYTHONDONTWRITEBYTECODE": "1", "SYNCSCAN_OWNED_REQUEST":"1"]
            let stdin = Pipe(), stdout = Pipe(), stderr = Pipe()
            process.standardInput = stdin; process.standardOutput = stdout; process.standardError = stderr
            try process.run()
            let seconds:TimeInterval = ["lab-qualify","qualification-run","packages-acquire"].contains(action) ? 1800 : (action=="prepare" ? 180 : 120)
            let deadline=WorkerDeadline(process:process,seconds:seconds)
            defer { deadline.cancel() }
            try stdin.fileHandleForWriting.write(contentsOf: input + Data([10]))
            defer { try? stdin.fileHandleForWriting.close() }
            let output = stdout.fileHandleForReading.readDataToEndOfFile()
            let errors = stderr.fileHandleForReading.readDataToEndOfFile()
            process.waitUntilExit()
            if deadline.didExpire { throw ManagerError.message("The operation exceeded its time limit and its worker was stopped. USB readiness is not confirmed; partial SyncScan files may remain. Review removable-volume authorization before retrying.") }
            guard output.count <= 8_000_000 else { throw ManagerError.message("Manager response exceeded its limit") }
            guard let response = (try? JSONSerialization.jsonObject(with: output)) as? [String: Any] else {
                throw ManagerError.message("Manager engine stopped without a valid response. " + (String(data:errors.suffix(1800),encoding:.utf8) ?? "Diagnostic output was not UTF-8."))
            }
            guard response["ok"] as? Bool == true, process.terminationStatus == 0 else {
                throw ManagerError.message(response["error"] as? String ?? String(data: errors, encoding: .utf8) ?? "The operation stopped safely")
            }
            return try JSONSerialization.data(withJSONObject: response["result"] ?? [:])
        }.value
    }

    public func authorizeFormat(plan: String) async throws {
        guard UUID(uuidString: plan) != nil else { throw ManagerError.message("Invalid device authorization") }
        func quote(_ s: String) -> String { "'" + s.replacingOccurrences(of: "'", with: "'\\''") + "'" }
        let args = [python.path, "-I", "-B", worker.path, "--home", home.path, "--authorized-format", plan]
        let command = args.map(quote).joined(separator: " ")
        let escaped = command.replacingOccurrences(of: "\\", with: "\\\\").replacingOccurrences(of: "\"", with: "\\\"")
        let script = "do shell script \"\(escaped)\" with administrator privileges with prompt \"SyncScan Manager will prepare only the external USB disk you confirmed.\""
        let runtime = self
        try await Task.detached(priority: .userInitiated) {
            _ = try runtime.verify()
            let process = Process(), output = Pipe(), errors = Pipe()
            process.executableURL = URL(fileURLWithPath: "/usr/bin/osascript")
            process.arguments = ["-e", script]
            process.standardOutput = output; process.standardError = errors
            try process.run()
            let data = output.fileHandleForReading.readDataToEndOfFile()
            let failure = errors.fileHandleForReading.readDataToEndOfFile()
            process.waitUntilExit()
            guard process.terminationStatus == 0, dictionary(data)["formatted"] as? Bool == true else {
                throw ManagerError.message(String(data: failure, encoding: .utf8) ?? "macOS did not authorize formatting. The USB is not ready.")
            }
        }.value
    }
}

public func dictionary(_ data: Data) -> [String: Any] { (try? JSONSerialization.jsonObject(with: data) as? [String: Any]) ?? [:] }
