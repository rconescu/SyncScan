import SwiftUI
import AppKit
import ManagerShared

@MainActor final class SimulatorModel: ObservableObject {
    let session = SimulatorSession()
    @Published var url: URL?
    @Published var status = "Starting SYNC 3 Simulator"
    @Published var apimOnly = false
    @Published var environment = "stock"
    var runtime: Runtime?
    func start() {
        do {
            if runtime == nil {
                let home = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("SYNC 3 Simulator")
                runtime = try Runtime(home: home)
                session.changed = { [weak self] in self?.url = self?.session.url; self?.status = self?.session.status ?? "Stopped" }
            }
            try session.launch(runtime: runtime!, apimOnly: apimOnly, environment: environment)
        } catch { status = error.localizedDescription }
    }
}
final class SimulatorDelegate: NSObject, NSApplicationDelegate {
    weak var model: SimulatorModel?
    func applicationWillTerminate(_ notification: Notification) { MainActor.assumeIsolated { model?.session.stop() } }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
@main struct SyncScanSimulatorApp: App {
    @NSApplicationDelegateAdaptor(SimulatorDelegate.self) var delegate
    @StateObject private var model = SimulatorModel()
    var body: some Scene {
        WindowGroup("SYNC 3 Simulator") {
            VStack(spacing: 0) {
                HStack { Picker("Testing mode",selection: $model.apimOnly) { Text("Full vehicle").tag(false); Text("APIM only").tag(true) }.frame(width: 220).onChange(of: model.apimOnly) { _, _ in model.session.stop();model.start() }; if model.apimOnly { Picker("Environment",selection: $model.environment) { Text("Stock model").tag("stock");Text("Homebrew model").tag("homebrew") }.frame(width:220).onChange(of:model.environment) { _,_ in model.session.stop();model.start() } }; Label(model.status, systemImage: "display").font(.caption); Spacer(); Button("Restart") { model.session.stop(); model.start() } }.padding(12)
                if let url = model.url { SimulatorView(url: url) }
                else { VStack(spacing: 16) { Image(systemName: "display").font(.system(size: 48)); Text(model.status).textSelection(.enabled); Text("Application-level simulation. QNX, APIM peripherals and physical vehicle behavior remain unqualified.").foregroundStyle(.secondary) }.frame(maxWidth: .infinity, maxHeight: .infinity).padding() }
            }.frame(minWidth: 900, minHeight: 680).task { delegate.model = model; model.start() }
        }.defaultSize(width: 1080, height: 850)
    }
}
