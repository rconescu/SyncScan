import SwiftUI
import AppKit

final class AppDelegate: NSObject, NSApplicationDelegate {
    weak var model: ManagerModel?
    func applicationWillTerminate(_ notification: Notification) { MainActor.assumeIsolated { model?.stopSimulator() } }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { false }
}

@main struct SyncScanManagerApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) var delegate
    @StateObject private var model = ManagerModel()
    var body: some Scene {
        WindowGroup("SyncScan Manager") { ContentView().environmentObject(model).onAppear { delegate.model = model } }.defaultSize(width: 1180, height: 790)
        Settings { ContentView().environmentObject(model).frame(width: 1100, height: 740).onAppear { model.section = "Settings" } }
    }
}
