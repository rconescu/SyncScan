import SwiftUI
import AppKit
import ManagerShared

@MainActor final class SimulatorModel: ObservableObject {
    let session = SimulatorSession()
    @Published var url: URL?
    @Published var status = "Starting SYNC 3 Simulator"
    @Published var apimOnly = false
    @Published var environment = "stock"
    @Published var mode = EmulatorMode.application
    @Published var twinReport: [String: Any] = [:]
    @Published var twinBusy = false
    @Published var laboratoryBusy = false
    @Published var laboratoryFailure = ""
    @Published var twinFailure = ""
    let virtualLab = VirtualLabModel()
    var runtime: Runtime?
    var managementRuntime: Runtime?
    func start() {
        guard mode == .application else { return }
        do {
            if runtime == nil {
                let home = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("SYNC 3 Simulator")
                runtime = try Runtime(home: home)
                session.changed = { [weak self] in self?.url = self?.session.url; self?.status = self?.session.status ?? "Stopped" }
            }
            try session.launch(runtime: runtime!, apimOnly: apimOnly, environment: environment)
        } catch { status = error.localizedDescription }
    }
    func changeMode() {
        session.stop()
        switch mode {
        case .application: start()
        case .qnxLab: if virtualLab.report.isEmpty { inspectLab() }
        case .qnxUnavailable: break
        case .digitalTwin: inspectTwin()
        }
    }
    private func sharedRuntime() throws -> Runtime {
        if let managementRuntime { return managementRuntime }
        let value = try Runtime()
        managementRuntime = value
        return value
    }
    func inspectLab(qualify: Bool = false) {
        laboratoryFailure = ""
        do { virtualLab.run(runtime: try sharedRuntime(), qualify: qualify) { [weak self] active in self?.laboratoryBusy = active } }
        catch { laboratoryFailure = error.localizedDescription }
    }
    func inspectTwin() {
        guard !twinBusy else { return }
        twinBusy = true; twinFailure = ""
        Task {
            defer { twinBusy = false }
            do { twinReport = dictionary(try await sharedRuntime().run(["action": "digital-twin-report"])) }
            catch { twinFailure = error.localizedDescription }
        }
    }
}
final class SimulatorDelegate: NSObject, NSApplicationDelegate {
    weak var model: SimulatorModel?
    var instance: ApplicationInstance?
    func applicationDidFinishLaunching(_ notification: Notification) {
        do { instance=try ApplicationInstance(home: FileManager.default.urls(for:.applicationSupportDirectory,in:.userDomainMask)[0].appendingPathComponent("SYNC 3 Simulator"),name:"simulator") }
        catch { NSApp.terminate(nil) }
    }
    func applicationWillTerminate(_ notification: Notification) { MainActor.assumeIsolated { model?.session.stop() } }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
@main struct SyncScanSimulatorApp: App {
    @NSApplicationDelegateAdaptor(SimulatorDelegate.self) var delegate
    @StateObject private var model = SimulatorModel()
    var body: some Scene {
        WindowGroup("SYNC 3 Simulator") {
            SimulatorRootView(model: model)
                .frame(minWidth: 900, minHeight: 680)
                .task { delegate.model = model; model.start() }
        }.defaultSize(width: 1080, height: 850)
    }
}


private struct SimulatorRootView: View {
    @ObservedObject var model: SimulatorModel
    var body: some View {
        VStack(spacing: 0) {
            Picker("Environment", selection: $model.mode) {
                ForEach(EmulatorMode.allCases) { mode in Text(mode.title).tag(mode) }
            }.pickerStyle(.segmented).padding(12)
                .disabled(model.laboratoryBusy || model.twinBusy)
                .onChange(of: model.mode) { _, _ in model.changeMode() }
            if model.mode == .application {
                applicationControls
                if let url = model.url { SimulatorView(url: url) }
                else { VStack(spacing: 16) { Image(systemName: "display").font(.system(size: 48)); Text(model.status).textSelection(.enabled); Text("Application-level simulation. QNX, APIM peripherals and physical vehicle behavior remain unqualified.").foregroundStyle(.secondary) }.frame(maxWidth: .infinity, maxHeight: .infinity).padding() }
            } else if model.mode == .qnxLab {
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        if !model.laboratoryFailure.isEmpty { Label(model.laboratoryFailure, systemImage: "exclamationmark.triangle").foregroundStyle(.orange).textSelection(.enabled) }
                        VirtualLabView(model: model.virtualLab, inspect: { model.inspectLab() }, qualify: { model.inspectLab(qualify: true) })
                    }.padding(24)
                }
            } else if model.mode == .qnxUnavailable {
                ScrollView { VStack(alignment:.leading,spacing:20) {
                    Text("Genuine QNX execution is unavailable").font(.title2.bold())
                    Text("A matching licensed ARM32 QNX SDK, runtime and compatible board support are required. Neither the application simulator nor ARM Linux execution is QNX or full APIM emulation.")
                    QNXAccessView()
                    Button("Return to Application Simulator") { model.mode = .application }
                }.padding(28).frame(maxWidth:.infinity,alignment:.leading) }
            } else { twinView }
        }
    }
    private var applicationControls: some View {
        HStack {
            Text("Reference: SYNC 3.4.23188 · application simulation, not factory execution").font(.caption).foregroundStyle(.secondary)
            Picker("Scope", selection: $model.apimOnly) { Text("Full vehicle").tag(false); Text("APIM only").tag(true) }
                .frame(width: 220).onChange(of: model.apimOnly) { _, _ in model.session.stop(); model.start() }
            if model.apimOnly {
                Picker("Environment", selection: $model.environment) { Text("Stock model").tag("stock"); Text("Homebrew model").tag("homebrew") }
                    .frame(width: 220).onChange(of: model.environment) { _, _ in model.session.stop(); model.start() }
            }
            Label(model.status, systemImage: "display").font(.caption)
            Spacer()
            Button("Restart") { model.session.stop(); model.start() }
        }.padding(12)
    }
    private var twinView: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                Label("APIM Digital Twin", systemImage: "square.stack.3d.up").font(.title.bold())
                Text("Vehicle-specific replication manifests and package evidence. Logical partition overlays and acquired software do not establish bootable QNX, factory SYNC or actual FMods execution.").foregroundStyle(.secondary)
                HStack {
                    Button("Refresh Replication Evidence") { model.inspectTwin() }.disabled(model.twinBusy)
                    Button("Open SyncScan Manager") { NSWorkspace.shared.openApplication(at: URL(fileURLWithPath: "/Applications/SyncScan Manager.app"), configuration: .init()) }
                }
                Text("Use Manager to select a vehicle, create stock or homebrew plans, import metadata and acquire authorized exact packages.").font(.callout).foregroundStyle(.secondary)
                if model.twinBusy { ProgressView("Reading replication evidence") }
                if !model.twinFailure.isEmpty { Label(model.twinFailure, systemImage: "exclamationmark.triangle").foregroundStyle(.orange).textSelection(.enabled) }
                let profiles = model.twinReport["profiles"] as? [[String: Any]] ?? []
                if profiles.isEmpty && !model.twinBusy { Text("No APIM replication profile is available. Import storage-protected physical discovery results in Manager to establish reference evidence.") }
                ForEach(Array(profiles.enumerated()), id: \.offset) { _, profile in
                    VStack(alignment: .leading, spacing: 12) {
                        Text(profile["vehicle"] as? String ?? profile["id"] as? String ?? "APIM profile").font(.headline)
                        Text(profile["environment"] as? String ?? "Unknown environment").font(.caption).foregroundStyle(.secondary)
                        Text(profile["status"] as? String ?? "Reviewable plan; execution unqualified").textSelection(.enabled)
                        DisclosureGroup("Replication manifest and fidelity") { Text(labJSON(profile)).font(.system(.caption, design: .monospaced)).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading) }
                    }.padding(20).frame(maxWidth: .infinity, alignment: .leading).background(.background, in: RoundedRectangle(cornerRadius: 12))
                }
                if !model.twinReport.isEmpty { DisclosureGroup("Provider, cache and qualification details") { Text(labJSON(model.twinReport)).font(.system(.caption, design: .monospaced)).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading) } }
            }.padding(28).frame(maxWidth: 1000, alignment: .leading).frame(maxWidth: .infinity, alignment: .topLeading)
        }
    }
}
