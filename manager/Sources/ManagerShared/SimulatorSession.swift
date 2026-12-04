import Foundation
import Darwin
import Combine
import SwiftUI

/// Owned process lifecycle for the standalone simulator product.
@MainActor public final class SimulatorSession: ObservableObject {
    @Published public private(set) var url: URL?
    @Published public private(set) var status = "Stopped"
    public var changed: (() -> Void)?
    private var process: Process?
    private var errors: Pipe?
    private var output: Pipe?
    private var lifetime: Pipe?
    private var generation = UUID()
    public init() {}

    public func launch(runtime: Runtime, profile: String? = nil, contextHome: URL? = nil, apimOnly: Bool = false, environment: String = "stock") throws {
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
        if let contextHome { task.arguments! += ["--context-home", contextHome.path] }
        if apimOnly { task.arguments! += ["--apim-only", "--environment", environment == "homebrew" ? "homebrew" : "stock"] }
        task.currentDirectoryURL = runtime.home
        task.environment = ["PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": FileManager.default.homeDirectoryForCurrentUser.path, "SYNCSCAN_OWNED_SESSION": "1"]
        let owner = Pipe()
        task.standardInput = owner; task.standardOutput = pipe
        task.standardError = errorPipe
        let buffer = SimulatorLineBuffer()
        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else { return }
            if let line = buffer.append(data), let address = dictionary(line)["url"] as? String, let url = URL(string: address), url.host == "127.0.0.1" {
                Task { @MainActor [weak self] in
                    guard let self, self.generation == lifetime else { return }
                    self.url = url; self.status = apimOnly ? "Shared production engine · APIM-only application model" : "Shared production engine · virtual vehicle"; self.changed?()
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
        try task.run(); process = task; output = pipe; errors = errorPipe; self.lifetime = owner; status = "Starting bundled simulator"; changed?()
        Task { [weak self] in
            try? await Task.sleep(nanoseconds:15_000_000_000)
            guard let self,self.generation==lifetime,self.url==nil,self.process?.isRunning==true else { return }
            self.stop();self.status="Simulator startup timed out. Restart or inspect its diagnostic log.";self.changed?()
        }
    }
    public func stop() {
        generation = UUID()
        output?.fileHandleForReading.readabilityHandler = nil
        errors?.fileHandleForReading.readabilityHandler = nil
        try? lifetime?.fileHandleForWriting.close()
        if let owned = process, owned.isRunning {
            owned.terminate()
            // Reap off the UI thread, with a bounded last resort for this exact
            // Process handle only. Never kill a process by name or port.
            DispatchQueue.global().async {
                for _ in 0..<40 { if !owned.isRunning { break }; Thread.sleep(forTimeInterval: 0.05) }
                if owned.isRunning { Darwin.kill(owned.processIdentifier, SIGKILL) }
                owned.waitUntilExit()
            }
        }
        process = nil; output = nil; errors = nil; lifetime = nil; url = nil; status = "Stopped"; changed?()
    }
}

/// Product modes describe execution evidence, rather than implying APIM fidelity.
public enum EmulatorMode: String, CaseIterable, Identifiable {
    case application = "application"
    case qnxLab = "qnx-lab"
    case qnxUnavailable = "qnx-unavailable"
    case digitalTwin = "digital-twin"
    public var id: String { rawValue }
    public var title: String {
        switch self {
        case .application: return "Application Simulator"
        case .qnxLab: return "ARM Linux Lab"
        case .qnxUnavailable: return "QNX Virtual Lab · Unavailable"
        case .digitalTwin: return "APIM Digital Twin"
        }
    }
}

/// Both native products execute the same bounded worker qualification action.
/// Merely presenting this model never launches a virtual machine.
@MainActor public final class VirtualLabModel: ObservableObject {
    @Published public var report: [String: Any] = [:]
    @Published public var memoryMiB = 256
    @Published public var cpus = 1
    @Published public private(set) var busy = false
    @Published public private(set) var activity = "Ready to inspect the reference environment"
    @Published public private(set) var failure = ""
    @Published public private(set) var completed = 0.0
    @Published public private(set) var total = 0.0
    @Published public private(set) var determinate = false
    public init() {}

    public func run(runtime: Runtime, qualify: Bool, busyChanged: ((Bool) -> Void)? = nil) {
        guard !busy else { return }
        busy = true; busyChanged?(true); failure = ""; determinate = false
        activity = qualify ? "Preparing a bounded ARM reference qualification" : "Inspecting available runtime evidence"
        let request: [String: Any] = qualify
            ? ["action": "lab-qualify", "profile": "alpine-armv7-reference", "memory_mib": memoryMiB, "cpus": cpus]
            : ["action": "lab-report"]
        Task {
            let job = runtime.home.appendingPathComponent("jobs/lab-\(UUID().uuidString).json")
            let progress = Task {
                while !Task.isCancelled {
                    if let data = try? Data(contentsOf: job) {
                        let update = dictionary(data)
                        activity = update["activity"] as? String ?? activity
                        let done = (update["completed"] as? NSNumber)?.doubleValue ?? 0
                        let amount = (update["total"] as? NSNumber)?.doubleValue ?? 0
                        determinate = done.isFinite && amount.isFinite && amount > 0 && done >= 0 && done <= amount
                        if determinate { completed = done; total = amount }
                    }
                    try? await Task.sleep(nanoseconds: 300_000_000)
                }
            }
            defer {
                progress.cancel(); try? FileManager.default.removeItem(at: job)
                busy = false; busyChanged?(false)
            }
            do {
                report = dictionary(try await runtime.run(request, job: job))
                activity = qualify ? "Qualification finished; review the actual execution evidence" : "Runtime evidence updated"
            } catch { failure = error.localizedDescription; activity = "The lab operation stopped; review the limitation" }
        }
    }
}

/// Native rendering is deliberately separate from the application simulator's WebKit view.
public struct VirtualLabView: View {
    @ObservedObject private var model: VirtualLabModel
    private let blocked: Bool
    private let inspect: () -> Void
    private let qualify: () -> Void
    public init(model: VirtualLabModel, blocked: Bool = false, inspect: @escaping () -> Void, qualify: @escaping () -> Void) {
        self.model = model; self.blocked = blocked; self.inspect = inspect; self.qualify = qualify
    }
    public var body: some View {
        VStack(alignment: .leading, spacing: 20) {
            Label("ARM Linux Reference Lab", systemImage: "cpu").font(.title2.bold())
            Text("Execute and inspect a genuine ARM Linux reference guest. Matching QNX runtime, Ford APIM peripherals and factory SYNC execution have separate qualification gates.").foregroundStyle(.secondary)
            Text("QNX and factory SYNC remain blocked until a lawfully available matching runtime, toolchain and required platform interfaces are qualified. A Linux guest does not remove these dependencies.").font(.callout).foregroundStyle(.secondary)
            CommunityRuntimeView()
            HStack {
                Picker("Guest memory", selection: $model.memoryMiB) {
                    Text("256 MiB").tag(256); Text("512 MiB").tag(512); Text("1 GiB").tag(1024)
                }.frame(maxWidth: 240)
                Picker("Virtual CPUs", selection: $model.cpus) { Text("1").tag(1); Text("2").tag(2) }.frame(maxWidth: 180)
            }.disabled(model.busy || blocked)
            Text("Bounded reference profile: alpine-armv7-reference. Conservative limits protect this 24 GB Mac. Dependencies are acquired and verified automatically when authorized; the qualification guest shuts down before completion.").font(.caption).foregroundStyle(.secondary)
            HStack {
                Button("Inspect Runtime Evidence", action: inspect)
                Button("Run ARM Reference Qualification", action: qualify).buttonStyle(.borderedProminent).tint(.teal)
            }.disabled(model.busy || blocked)
            if model.busy {
                Text(model.activity).font(.callout)
                if model.determinate { ProgressView(value: model.completed, total: model.total) } else { ProgressView().progressViewStyle(.linear) }
                Text("Progress follows completed work and verified downloads. Initial tool acquisition may take several minutes.").font(.caption).foregroundStyle(.secondary)
            }
            if !model.failure.isEmpty { Label(model.failure, systemImage: "exclamationmark.triangle").foregroundStyle(.orange).textSelection(.enabled) }
            if !model.report.isEmpty {
                Text(model.report["summary"] as? String ?? model.report["status"] as? String ?? "Runtime evidence").font(.headline).textSelection(.enabled)
                HStack(alignment: .top, spacing: 24) {
                    evidence("ARM reference guest", key: "arm_guest_executed")
                    evidence("Genuine QNX", key: "qnx_executed")
                    evidence("Factory SYNC", key: "factory_sync_executed")
                }
                if let blockers = model.report["blockers"] {
                    VStack(alignment: .leading, spacing: 8) {
                        Label("Runtime and licensing requirements", systemImage: "lock.shield").font(.headline)
                        Text(labJSON(blockers)).font(.callout).textSelection(.enabled)
                    }
                }
                ForEach(["limitations", "stages", "evidence", "results", "resources"], id: \.self) { key in
                    if let value = model.report[key] { DisclosureGroup(key.capitalized) { Text(labJSON(value)).font(.system(.caption, design: .monospaced)).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading).padding(.top, 8) } }
                }
                DisclosureGroup("Advanced execution report") { Text(labJSON(model.report)).font(.system(.caption, design: .monospaced)).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading).padding(.top, 8) }
            } else { Text("No execution is claimed until a returned report contains actual guest evidence. Inspecting the lab does not boot a VM.").font(.callout).foregroundStyle(.secondary) }
        }.padding(22).frame(maxWidth: .infinity, alignment: .leading).background(.background, in: RoundedRectangle(cornerRadius: 15)).overlay(RoundedRectangle(cornerRadius: 15).stroke(.quaternary))
    }
    private func evidence(_ title: String, key: String) -> some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(title).font(.caption).foregroundStyle(.secondary)
            Text((model.report[key] as? Bool) == true ? "Execution recorded" : "Not qualified").font(.callout.bold())
        }.frame(maxWidth: .infinity, alignment: .leading)
    }
}

public func labJSON(_ value: Any) -> String {
    if let data = try? JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted, .fragmentsAllowed]), let text = String(data: data, encoding: .utf8) { return text }
    return String(describing: value)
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
