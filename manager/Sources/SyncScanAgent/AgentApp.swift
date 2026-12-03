import AppKit
import ManagerShared
import UserNotifications

@MainActor final class Agent: NSObject, NSApplicationDelegate {
    var monitor: VolumeMonitor?
    var busy = false
    var repeatScan = false
    var runtime: Runtime?
    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.accessory)
        do { runtime = try Runtime(); _ = try runtime?.verify() }
        catch { NSLog("SyncScan background import unavailable: %@", error.localizedDescription); NSApp.terminate(nil); return }
        if let runtime, FileManager.default.fileExists(atPath: runtime.home.appendingPathComponent("background-notifications-requested").path) {
            Task { _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) }
        }
        monitor = VolumeMonitor { [weak self] in self?.scan() }
        scan()
    }
    func scan() {
        if busy { repeatScan = true; return }
        busy = true
        Task {
            defer { busy = false; if repeatScan { repeatScan = false; scan() } }
            do {
                if let data = try await runtime?.run(["action": "refresh"]) {
                    let result = dictionary(data)
                    let imported = (result["detected_imports"] as? [[String: Any]] ?? []).filter { $0["duplicate"] as? Bool != true }
                    if !imported.isEmpty {
                        let center = UNUserNotificationCenter.current()
                        if await center.notificationSettings().authorizationStatus == .authorized {
                            let content = UNMutableNotificationContent()
                            content.title = "SyncScan discovery imported"
                            content.body = "Returned data was archived. Open SyncScan Manager to review the report and next development milestone."
                            try await center.add(UNNotificationRequest(identifier: UUID().uuidString, content: content, trigger: nil))
                        }
                    }
                }
            }
            catch { NSLog("SyncScan import: %@", error.localizedDescription) }
        }
    }
}
@main struct AgentMain {
    @MainActor static func main() {
        let application = NSApplication.shared
        let delegate = Agent()
        application.delegate = delegate
        application.run()
    }
}
