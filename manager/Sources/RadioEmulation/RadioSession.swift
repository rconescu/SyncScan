import Foundation
import Combine
import AppKit

public enum RadioPower: Equatable { case off, starting, displayConnected, failed }
public enum RadioFailure: LocalizedError {
    case unavailable
    public var errorDescription: String? { "A required operating environment is unavailable." }
}

/// This gate has no Linux, browser, fixture, firmware-updater or test fallback.
/// No reviewed local environment currently satisfies normal-radio boot and rights.
public struct InstalledRadioEnvironment {
    private let resources:URL?
    public init(resources:URL? = Bundle.main.resourceURL) { self.resources=resources }
    public func configuration() throws -> EmulatorConfiguration {
        // Current builds intentionally contain no reviewed normal-radio boot
        // environment. A file placed here by an importer is not execution authority.
        guard let resources,FileManager.default.fileExists(atPath:resources.appendingPathComponent("QualifiedRadioEnvironment").path) else{throw RadioFailure.unavailable}
        // There are currently no qualified, authenticated boot profiles. Do not
        // execute a loose image, updater or externally supplied command instead.
        throw RadioFailure.unavailable
    }
    public func validate() throws { _ = try configuration() }
}

@MainActor public final class RadioSession: ObservableObject {
    @Published public private(set) var power: RadioPower = .off
    @Published public private(set) var failure = ""
    @Published public private(set) var image: CGImage?
    private var emulator:EmulatorProcess?
    private var generation=UUID()
    private var watchdog:Task<Void,Never>?
    @Published public private(set) var usbAttached=false
    public var usbAvailable:Bool { emulator?.running == true && emulator?.supportsVirtualUSB == true && image != nil }
    public let displayWidth = 800
    public let displayHeight = 480
    public init() {}
    public func start() {
        guard power != .starting, power != .displayConnected else { return }
        failure = ""; power = .starting
        let id=UUID();generation=id
        do {
            let config=try InstalledRadioEnvironment().configuration()
            let child=EmulatorProcess(configuration:config)
            child.frame={ [weak self] frame in Task { @MainActor [weak self] in
                guard let self,self.generation==id else{return};self.image=frame.image()
                // Display connection alone is never promoted to factory boot.
            }}
            child.failed={ [weak self] error in Task { @MainActor [weak self] in
                guard let self,self.generation==id else{return};self.stop();self.failure=RadioFailure.unavailable.localizedDescription;self.power = .failed
            }}
            emulator=child;try child.launch()
            watchdog=Task { [weak self] in
                try? await Task.sleep(for:.seconds(120))
                guard let self,self.generation==id,self.power == .starting else{return}
                self.stop();self.failure=RadioFailure.unavailable.localizedDescription;self.power = .failed
            }
        } catch { emulator?.stop();emulator=nil;image=nil;failure = error.localizedDescription;power = .failed }
    }
    public func touch(x:UInt16,y:UInt16,down:Bool){try? emulator?.touch(x:x,y:y,down:down)}
    public func chooseUSB() {
        guard usbAvailable,let emulator else{return}
        do{
            if usbAttached{try emulator.requestUSBRemoval();usbAttached=false;return}
            let panel=NSOpenPanel();panel.title="Insert virtual USB";panel.message="Choose a USB disk image. The original file stays unchanged.";panel.allowsMultipleSelection=false;panel.canChooseDirectories=false
            guard panel.runModal() == .OK,let source=panel.url else{return}
            try emulator.stageAndInsertUSB(source:source);usbAttached=true
        }catch{failure="The virtual USB could not be connected."}
    }
    public func stop() { generation=UUID();watchdog?.cancel();watchdog=nil;emulator?.stopAndWait();emulator=nil;image=nil;usbAttached=false;power = .off;failure = "" }
    public func restart() { stop(); start() }
}
