import Foundation
import Combine

/// Shared process lifecycle for Manager's embedded view and the standalone product.
@MainActor public final class SimulatorSession: ObservableObject {
    @Published public private(set) var url: URL?
    @Published public private(set) var status = "Stopped"
    public var changed: (() -> Void)?
    private var process: Process?
    private var errors: Pipe?
    private var output: Pipe?
    private var generation = UUID()
    public init() {}

    public func launch(runtime: Runtime, profile: String? = nil, apimOnly: Bool = false, environment: String = "stock") throws {
        if process?.isRunning == true { return }
        _ = try runtime.verify()
        let lifetime = UUID(); generation = lifetime
        let task = Process(), pipe = Pipe(), errorPipe = Pipe()
        let log = try DiagnosticLog(root: runtime.home, name: "simulator.log")
        errorPipe.fileHandleForReading.readabilityHandler = { handle in
            let bytes = handle.availableData
            if !bytes.isEmpty { try? log.append(bytes) }
        }
        task.executableURL = runtime.python
        task.arguments = ["-I", "-B", runtime.worker.path, "--home", runtime.home.path, "--simulator"]
        if let profile { task.arguments! += ["--profile", profile] }
        if apimOnly { task.arguments! += ["--apim-only", "--environment", environment == "homebrew" ? "homebrew" : "stock"] }
        task.currentDirectoryURL = runtime.home
        task.environment = ["PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": FileManager.default.homeDirectoryForCurrentUser.path]
        task.standardInput = FileHandle.nullDevice; task.standardOutput = pipe
        task.standardError = errorPipe
        let buffer = SimulatorLineBuffer()
        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else { return }
            if let line = buffer.append(data), let address = dictionary(line)["url"] as? String, let url = URL(string: address), url.host == "127.0.0.1" {
                Task { @MainActor [weak self] in
                    guard let self, self.generation == lifetime else { return }
                    self.url = url; self.status = "Shared production engine · virtual vehicle"; self.changed?()
                }
            }
        }
        task.terminationHandler = { [weak self] process in
            Task { @MainActor [weak self] in
                guard let self, self.generation == lifetime else { return }
                self.url = nil
                self.status = process.terminationStatus == 0 || process.terminationReason == .uncaughtSignal ? "Stopped" : "Simulator stopped; inspect its diagnostic log"
                self.changed?()
            }
        }
        try task.run(); process = task; output = pipe; errors = errorPipe; status = "Starting bundled simulator"; changed?()
    }
    public func stop() {
        generation = UUID()
        output?.fileHandleForReading.readabilityHandler = nil
        errors?.fileHandleForReading.readabilityHandler = nil
        if process?.isRunning == true { process?.terminate() }
        process = nil; output = nil; errors = nil; url = nil; status = "Stopped"; changed?()
    }
}

private final class SimulatorLineBuffer: @unchecked Sendable {
    private let lock = NSLock(); private var data = Data()
    func append(_ bytes: Data) -> Data? {
        lock.lock(); defer { lock.unlock() }
        guard data.count + bytes.count <= 65536 else { return nil }
        data.append(bytes)
        guard let end = data.firstIndex(of: 10) else { return nil }
        let line = data.prefix(upTo: end); data.removeSubrange(...end); return Data(line)
    }
}
