import SwiftUI
import AppKit
import RadioEmulation

private struct RadioDisplay: NSViewRepresentable {
    @ObservedObject var session:RadioSession
    func makeNSView(context: Context) -> GuestDisplay { let view=GuestDisplay();view.pointer={x,y,down in session.touch(x:x,y:y,down:down)};return view }
    func updateNSView(_ view: GuestDisplay, context: Context) { view.image=session.image }
}
@MainActor final class RadioDelegate: NSObject, NSApplicationDelegate {
    weak var session: RadioSession?
    func applicationWillTerminate(_ notification: Notification) { session?.stop() }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}
@main struct SyncScanSimulatorApp: App {
    @NSApplicationDelegateAdaptor(RadioDelegate.self) var delegate
    @StateObject private var session = RadioSession()
    var body: some Scene {
        Window("SYNC 3 Simulator", id: "radio") {
            VStack(spacing:0) {
                RadioDisplay(session:session).frame(minWidth:640,minHeight:384).aspectRatio(800.0/480.0,contentMode:.fit)
                    .background(Color.black).accessibilityLabel("SYNC 3 touchscreen — no guest output")
                HStack {
                    if session.power == .failed {
                        VStack(alignment:.leading,spacing:4) {
                            Text("Unable to boot SYNC 3.").font(.headline)
                            Text(session.failure).font(.callout).foregroundStyle(.secondary)
                        }
                    } else { Text(session.power == .off ? "Power off" : "Starting SYNC 3…").foregroundStyle(.secondary) }
                    Spacer()
                }.padding(16).frame(height:70)
            }.frame(minWidth:640,minHeight:454)
                .toolbar {
                    ToolbarItem(placement:.automatic) {
                        Button { if session.power == .starting || session.power == .displayConnected { session.stop() } else { session.start() } } label: {
                            Label(session.power == .failed ? "Retry" : session.power == .off ? "Power On" : "Power Off",systemImage:"power")
                        }.help("Start or stop the radio")
                    }
                    ToolbarItem(placement:.automatic) {
                        Button { session.restart() } label: { Label("Restart",systemImage:"arrow.clockwise") }
                            .disabled(session.power != .displayConnected).help("Restart the running radio")
                    }
                    ToolbarItem(placement:.automatic) {
                        Button(action:session.chooseUSB) { Label(session.usbAttached ? "Remove USB" : "Insert USB",systemImage:"externaldrive") }.disabled(!session.usbAvailable)
                            .help("Virtual USB is unavailable while the radio is off")
                    }
                    ToolbarItem(placement:.status) { Text("SYNC 3.4.23188").font(.caption).foregroundStyle(.secondary) }
                }
                .task { delegate.session=session;session.start() }
                .onDisappear { session.stop() }
        }.defaultSize(width:800,height:550).windowResizability(.contentMinSize)
            .commands { CommandGroup(replacing:.newItem) {} }
    }
}
