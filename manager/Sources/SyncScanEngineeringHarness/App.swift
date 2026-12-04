import SwiftUI
import AppKit
import ManagerShared

@MainActor final class SimulatorModel: ObservableObject {
    let session = SimulatorSession()
    let nativeApplication = NativeApplicationSession()
    @Published var url: URL?
    @Published var status = "Starting internal application harness"
    @Published var apimOnly = false
    @Published var environment = "stock"
    @Published var mode = EmulatorMode.application
    @Published var twinReport: [String: Any] = [:]
    @Published var twinBusy = false
    @Published var laboratoryBusy = false
    @Published var laboratoryFailure = ""
    @Published var twinFailure = ""
    @Published var vehicleProfiles: [[String:Any]] = []
    @Published var selectedVehicle = ""
    private var loadingProfiles = false
    private var initialized = false
    let virtualLab = VirtualLabModel()
    var runtime: Runtime?
    var managementRuntime: Runtime?
    func initialize() {
        guard !loadingProfiles else { return };loadingProfiles=true
        Task {
            defer { loadingProfiles=false }
            do {
                let value=dictionary(try await sharedRuntime().run(["action":"simulation-profiles"]))
                vehicleProfiles=value["profiles"] as? [[String:Any]] ?? []
                let choice=value["selected"] as? String ?? ""
                let changed=selectedVehicle != choice
                selectedVehicle=choice
                if !initialized { apimOnly = !choice.isEmpty;initialized=true;start() }
                else if changed && mode == .application { session.stop();nativeApplication.stop();apimOnly = !choice.isEmpty;start() }
            } catch { status="Saved vehicle profiles could not be loaded. \(error.localizedDescription)" }
        }
    }
    func changeVehicle(_ selection:String) {
        guard initialized else { return }
        selectedVehicle=selection
        session.stop(); nativeApplication.stop()
        Task {
            do {
                _ = try await sharedRuntime().run(["action":"simulation-select","profile":selectedVehicle])
                if !selectedVehicle.isEmpty { apimOnly=true }
                start()
            } catch { status=error.localizedDescription }
        }
    }
    func start() {
        guard mode == .application else { return }
        do {
            if runtime == nil {
                let home = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("SYNC 3 Simulator")
                runtime = try Runtime(home: home)
                session.changed = { [weak self] in self?.url = self?.session.url; self?.status = self?.session.status ?? "Stopped" }
            }
            if !selectedVehicle.isEmpty && vehicleProfiles.first(where: { $0["id"] as? String == selectedVehicle })?["has_context"] as? Bool != true {
                status="Scan this vehicle in Manager first, or select Reference fixtures explicitly. No vehicle data will be invented.";return
            }
            try session.launch(runtime: runtime!, profile:selectedVehicle.isEmpty ? nil : selectedVehicle, contextHome:selectedVehicle.isEmpty ? nil : try sharedRuntime().home, apimOnly: apimOnly, environment: environment)
        } catch { status = error.localizedDescription }
    }
    func changeMode() {
        session.stop(); nativeApplication.stop()
        switch mode {
        case .application: start()
        case .qnxLab: if virtualLab.report.isEmpty { inspectLab() }
        case .qnxUnavailable: break
        case .digitalTwin: inspectTwin()
        }
    }
    func launchNativeApplication() {
        let profile = selectedVehicle, scope = apimOnly, environment = self.environment
        let request = nativeApplication.beginLaunchRequest()
        Task {
            do {
                let owner = try sharedRuntime()
                let context = profile.isEmpty ? nil : dictionary(try await owner.run(["action":"simulation-context", "profile":profile]))
                guard nativeApplication.isCurrentLaunchRequest(request), mode == .application,
                      selectedVehicle == profile, apimOnly == scope, self.environment == environment else { return }
                try nativeApplication.launch(runtime: Runtime(home: runtime?.home), profile: profile.isEmpty ? nil : profile, apimOnly: scope, context: context)
            } catch {
                if nativeApplication.isCurrentLaunchRequest(request) { status = error.localizedDescription }
            }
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
    func applicationWillTerminate(_ notification: Notification) { MainActor.assumeIsolated { model?.session.stop(); model?.nativeApplication.stop() } }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
@main struct SyncScanSimulatorApp: App {
    @NSApplicationDelegateAdaptor(SimulatorDelegate.self) var delegate
    @StateObject private var model = SimulatorModel()
    var body: some Scene {
        WindowGroup("SyncScan Engineering Harness") {
            SimulatorRootView(model: model)
                .frame(minWidth: 900, minHeight: 680)
                .task { delegate.model = model; model.initialize() }
                .onReceive(NotificationCenter.default.publisher(for:NSApplication.didBecomeActiveNotification)) { _ in model.initialize() }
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
                    Text("Matching legacy ARM32 QNX headers, startup files, runtime and board support are required. A source-built GNU compiler alone does not supply them. Neither the application simulator nor ARM Linux execution is QNX or full APIM emulation.")
                    CommunityRuntimeView()
                    Button("Return to Application Simulator") { model.mode = .application }
                }.padding(28).frame(maxWidth:.infinity,alignment:.leading) }
            } else { twinView }
        }
    }
    private var applicationControls: some View {
        VStack(alignment:.leading) {
        HStack {
            Picker("Saved vehicle",selection:Binding(get:{model.selectedVehicle},set:{model.changeVehicle($0)})) {
                Text("Reference fixtures").tag("")
                ForEach(model.vehicleProfiles.indices,id:\.self) { i in Text(model.vehicleProfiles[i]["model"] as? String ?? "Vehicle").tag(model.vehicleProfiles[i]["id"] as? String ?? "") }
            }.frame(maxWidth:350)
            Text(model.selectedVehicle.isEmpty ? "Synthetic reference data" : "Saved radio observations; operations remain simulated").font(.caption).foregroundStyle(.secondary)
        }
        HStack {
            Text("Reference: SYNC 3.4.23188 · application simulation, not factory execution").font(.caption).foregroundStyle(.secondary)
            Picker("Scope", selection: $model.apimOnly) { Text("Full vehicle").tag(false); Text("APIM only").tag(true) }
                .frame(width: 220).onChange(of: model.apimOnly) { _, _ in model.session.stop(); model.nativeApplication.stop(); model.start() }
            if model.apimOnly {
                Picker("Environment", selection: $model.environment) { Text("Stock model").tag("stock"); Text("Homebrew model").tag("homebrew") }
                    .frame(width: 220).onChange(of: model.environment) { _, _ in model.session.stop(); model.nativeApplication.stop(); model.start() }
            }
            Label(model.status, systemImage: "display").font(.caption)
            Spacer()
            Button("Restart") { model.session.stop(); model.nativeApplication.stop(); model.start() }
        }
        NativeApplicationControls(session:model.nativeApplication, available:model.selectedVehicle.isEmpty || model.apimOnly, launch:model.launchNativeApplication)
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

private struct NativeApplicationControls: View {
    @ObservedObject var session: NativeApplicationSession
    let available: Bool
    let launch: () -> Void
    var body: some View {
        HStack {
            Button(session.running ? "Show Native SyncScan" : "Open Native SyncScan", action:launch).disabled(!available)
            if session.running { Button("Close Native App") { session.stop() } }
            Text(available ? "SyncScan's C touchscreen renderer. No factory SYNC or QNX execution." : "Use APIM only for a saved radio scan.").font(.caption).foregroundStyle(.secondary)
        }
    }
}
