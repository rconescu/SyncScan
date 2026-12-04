import Foundation
import Darwin
import Combine
import AppKit

/// Owns the actual C/SDL production renderer. No web server, SDK download,
/// vehicle device or factory binary is involved in this session.
@MainActor public final class NativeApplicationSession: ObservableObject {
    @Published public private(set) var running = false
    @Published public private(set) var status = "Native touchscreen app is stopped"
    private var process: Process?
    private var lifetime: Pipe?
    private var errors: Pipe?
    private var generation = UUID()
    private var launchRequest = UUID()
    public init() {}
    public func beginLaunchRequest() -> UUID { launchRequest = UUID(); return launchRequest }
    public func isCurrentLaunchRequest(_ id: UUID) -> Bool { launchRequest == id }

    public static func arguments(profile: String?, apimOnly: Bool, context: [String:Any]?, state: URL) throws -> [String] {
        if let profile, !profile.isEmpty {
            guard UUID(uuidString: profile) != nil, context != nil, apimOnly else {
                throw ManagerError.message("Saved vehicle scans support radio-only testing. Select reference data for virtual vehicle tests.")
            }
        }
        var args = ["--simulate", "--profile", apimOnly ? "radio-only" : "sim-f150-2016", "--state-dir", state.path, "--owned"]
        let matches = (context?["partitions"] as? [[String:Any]] ?? []).filter { $0["mount"] as? String == "/fs/rwdata" }
        if matches.count == 1 {
            guard let total = matches[0]["total_bytes"] as? NSNumber,
                  let available = matches[0]["available_bytes"] as? NSNumber,
                  total.doubleValue > 0, total.doubleValue < Double(Int64.max),
                  available.doubleValue >= 0, available.doubleValue <= total.doubleValue,
                  total.doubleValue == Double(total.uint64Value), available.doubleValue == Double(available.uint64Value) else {
                throw ManagerError.message("The saved storage measurement needs review.")
            }
            args += ["--observed-storage", total.stringValue, available.stringValue]
        }
        return args
    }

    public func launch(runtime: Runtime, profile: String?, apimOnly: Bool, context: [String:Any]?) throws {
        if let process, process.isRunning {
            NSRunningApplication(processIdentifier:process.processIdentifier)?.activate(options:[.activateAllWindows])
            return
        }
        _ = try runtime.verify()
        let base = runtime.home.appendingPathComponent("native-touchscreen", isDirectory: true)
        let identity = profile.flatMap { UUID(uuidString: $0)?.uuidString } ?? (apimOnly ? "radio-reference" : "vehicle-reference")
        let state = base.appendingPathComponent(identity, isDirectory: true)
        guard base.standardizedFileURL == base.resolvingSymlinksInPath().standardizedFileURL else { throw ManagerError.message("The native app's saved files need review.") }
        try FileManager.default.createDirectory(at: base, withIntermediateDirectories: true, attributes: [.posixPermissions: 0o700])
        let args = try Self.arguments(profile: profile, apimOnly: apimOnly, context: context, state: state)
        let task = Process(), owner = Pipe(), errorPipe = Pipe(), id = UUID()
        let log = try DiagnosticLog(root: runtime.home, name: "native-touchscreen.log")
        task.executableURL = runtime.resources.appendingPathComponent("SyncScan Native.app/Contents/MacOS/syncscan_native")
        task.arguments = args
        task.currentDirectoryURL = runtime.home
        task.environment = ["PATH":"/usr/bin:/bin", "HOME":FileManager.default.homeDirectoryForCurrentUser.path]
        task.standardInput = owner; task.standardOutput = FileHandle.nullDevice; task.standardError = errorPipe
        errorPipe.fileHandleForReading.readabilityHandler = { handle in
            let data = handle.availableData
            if !data.isEmpty { try? log.append(data) }
        }
        task.terminationHandler = { [weak self] child in
            Task { @MainActor [weak self] in
                guard let self, self.generation == id else { return }
                self.running = false
                self.status = child.terminationStatus == 0 ? "Native touchscreen app is stopped" : "Native app stopped. See its diagnostic log."
                self.errors?.fileHandleForReading.readabilityHandler = nil
                self.process = nil; self.lifetime = nil; self.errors = nil
            }
        }
        try task.run(); process = task; lifetime = owner; errors = errorPipe; generation = id
        running = true; status = "Native C touchscreen app · shared production engine · simulation"
    }

    public func stop() {
        launchRequest = UUID(); generation = UUID(); errors?.fileHandleForReading.readabilityHandler = nil
        try? lifetime?.fileHandleForWriting.close()
        if let owned = process {
            DispatchQueue.global().async {
                for _ in 0..<40 { if !owned.isRunning { break }; Thread.sleep(forTimeInterval: 0.05) }
                if owned.isRunning { owned.terminate() }
                for _ in 0..<20 { if !owned.isRunning { break }; Thread.sleep(forTimeInterval: 0.05) }
                if owned.isRunning { Darwin.kill(owned.processIdentifier, SIGKILL) }
                owned.waitUntilExit()
            }
        }
        process = nil; lifetime = nil; errors = nil; running = false; status = "Native touchscreen app is stopped"
    }
}
