import SwiftUI
import AppKit
import ManagerShared

final class AppDelegate: NSObject, NSApplicationDelegate {
    weak var model: ManagerModel?
    var instance: ApplicationInstance?
    func applicationDidFinishLaunching(_ notification: Notification) {
        do { instance=try ApplicationInstance(home: Runtime().home,name:"manager") }
        catch { NSApp.terminate(nil) }
    }
    func applicationWillTerminate(_ notification: Notification) { MainActor.assumeIsolated { model?.monitor=nil;model?.providerMonitor?.stop() } }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}

@main struct SyncScanManagerApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) var delegate
    @StateObject private var model = ManagerModel()
    var body: some Scene {
        WindowGroup("SyncScan Manager") { ContentView().environmentObject(model).onAppear { delegate.model = model } }.defaultSize(width: 1180, height: 790)
        Settings { ContentView(settingsOnly: true).environmentObject(model).frame(width: 960, height: 700) }
        .commands {
            CommandMenu("Development") {
                Button("Knowledge Research") { model.section="Knowledge Base" }
                Button("Software Library") { model.section="APIM Digital Twin" }
                Button("Homebrew Entry Test") { model.prepareUSB(kind:"discovery") }
                Button("Qualification Center") { model.section="Qualification Center" }
                Button("Build Portable Products") { model.buildNativeProducts() }
                Button("Open Standalone Simulator") { model.openStandaloneSimulator() }
                Button("View Development Handoff") { model.showHandoff() }
                Button("Continue Development With Scan Results") { model.continueDevelopment() }.disabled(model.runtime?.qualificationOnly == true || model.state["handoff"] as? String == nil)
            }
        }
    }
}
