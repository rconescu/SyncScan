import SwiftUI
import WebKit
import ManagerShared

struct ContentView: View {
    @EnvironmentObject var model: ManagerModel
    @State private var newName = ""
    @State private var newModel = ""
    private let sections = [("Home", "house"), ("USB Preparation", "externaldrive"), ("Vehicles", "car.2"), ("Emulator", "display"), ("Installation", "square.and.arrow.down"), ("Updates", "arrow.triangle.2.circlepath"), ("Backups", "externaldrive.badge.timemachine"), ("Reports", "doc.text.magnifyingglass"), ("Activity", "clock"), ("Settings", "gearshape")]
    var body: some View {
        NavigationSplitView {
            VStack(alignment: .leading, spacing: 22) {
                HStack(spacing: 10) { truckMark.resizable().scaledToFit().padding(3).frame(width: 42, height: 42).background(.teal, in: RoundedRectangle(cornerRadius: 11)).accessibilityLabel("SyncScan pickup front"); VStack(alignment: .leading) { Text("SyncScan").font(.title2.bold()); Text("MANAGER").font(.system(size: 9, weight: .semibold)).tracking(3).foregroundStyle(.secondary) } }.padding(.horizontal, 14).padding(.top, 16)
                List(selection: Binding<String?>(get: { model.section }, set: { if let value = $0 { model.section = value } })) {
                    ForEach(sections, id: \.0) { item in Label { Text(item.0) } icon: { if item.0 == "Vehicles" { truckMark.resizable().scaledToFit().frame(width: 20, height: 20) } else { Image(systemName: item.1) } }.tag(item.0).padding(.vertical, 4) }
                }.listStyle(.sidebar)
                VStack(alignment: .leading, spacing: 5) { Label("Your data stays on this Mac", systemImage: "lock.shield").font(.caption); Text("Discovery and simulation · v0.3.1").font(.caption2).foregroundStyle(.secondary) }.padding(18)
            }.navigationSplitViewColumnWidth(min: 200, ideal: 218, max: 260)
        } detail: {
            VStack(spacing: 0) {
                if model.busy {
                    VStack(alignment: .leading, spacing: 7) { Text(model.activity).font(.callout); if model.progressIsDeterminate { ProgressView(value: model.completed, total: model.total) } else { ProgressView().progressViewStyle(.linear) } }.padding(16).background(.quaternary.opacity(0.4))
                }
                if !model.message.isEmpty {
                    HStack(alignment: .top) { Image(systemName: model.failed ? "exclamationmark.triangle.fill" : "checkmark.circle.fill").foregroundStyle(model.failed ? Color.orange : Color.teal); Text(model.message).font(.callout).textSelection(.enabled); Spacer(); Button { model.message = "" } label: { Image(systemName: "xmark") }.buttonStyle(.plain).accessibilityLabel("Dismiss message") }.padding(16).background(model.failed ? Color.orange.opacity(0.08) : Color.teal.opacity(0.08))
                }
                if model.section == "Emulator", let url = model.simulatorURL {
                    HStack { Label(model.simulatorStatus, systemImage: "display").font(.caption); Spacer(); Button("Stop Simulator") { model.stopSimulator() } }.padding(12)
                    SimulatorView(url: url)
                } else {
                    ScrollView { VStack(alignment: .leading, spacing: 24) { content }.padding(32).frame(maxWidth: 1040, alignment: .leading).frame(maxWidth: .infinity, alignment: .topLeading) }
                }
            }.background(Color(nsColor: .windowBackgroundColor))
                .navigationTitle(model.section == "Home" ? "SyncScan Manager" : model.section)
                .toolbar { ToolbarItem { Button { model.scan() } label: { Label("Refresh", systemImage: "arrow.clockwise") }.disabled(model.busy) } }
        }
        .frame(minWidth: 1020, minHeight: 700)
        .task { model.start() }
        .sheet(isPresented: $model.showingReport) { VStack(alignment: .leading) { HStack { Text("Diagnostic report").font(.title2); Spacer(); Button("Done") { model.showingReport = false } }; ScrollView { Text(model.reportText).font(.system(.caption, design: .monospaced)).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading) } }.padding(24).frame(width: 800, height: 600) }
    }

    private var truckMark: Image {
        let resources = model.runtime?.resources ?? Bundle.main.resourceURL!
        let image = NSImage(contentsOf: resources.appendingPathComponent("TruckMark.png")) ?? NSImage(size: NSSize(width: 512, height: 512))
        return Image(nsImage: image).renderingMode(.original)
    }

    @ViewBuilder private var content: some View {
        switch model.section {
        case "Home": home
        case "USB Preparation": usb
        case "Vehicles": vehicles
        case "Emulator": emulator
        case "Installation": installation
        case "Updates": updates
        case "Backups": backups
        case "Reports": reports
        case "Activity": activity
        default: settings
        }
    }
    private func heading(_ title: String, _ subtitle: String) -> some View { VStack(alignment: .leading, spacing: 8) { Text(title).font(.system(size: 31, weight: .semibold)); Text(subtitle).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true) } }
    private func card<Content: View>(_ title: String, symbol: String, @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 16) { Label { Text(title) } icon: { if symbol == "car" { truckMark.resizable().scaledToFit().frame(width: 22, height: 22) } else { Image(systemName: symbol) } }.font(.headline); content() }.padding(22).frame(maxWidth: .infinity, alignment: .leading).background(.background, in: RoundedRectangle(cornerRadius: 15)).overlay(RoundedRectangle(cornerRadius: 15).stroke(.quaternary))
    }
    private func small(_ title: String, _ value: String) -> some View { VStack(alignment: .leading, spacing: 7) { Text(title.uppercased()).font(.caption2.weight(.semibold)).foregroundStyle(.secondary); Text(value).font(.title3.weight(.medium)) }.frame(maxWidth: .infinity, alignment: .leading) }
    private var home: some View {
        VStack(alignment: .leading, spacing: 24) {
            heading("Your garage. A clearer view.", "Prepare a USB, discover your SYNC system, and bring the results straight back here.")
            HStack(spacing: 20) {
                card("Discover your SYNC", symbol: "externaldrive.badge.plus") { Text("Insert a spare USB drive. Manager chooses the discovery package, protects earlier results, verifies every file and safely ejects it.").foregroundStyle(.secondary); Button("Prepare Discovery USB") { model.section = "USB Preparation" }.buttonStyle(.borderedProminent).tint(.teal).controlSize(.large) }
                card("Explore the touchscreen", symbol: "display") { Text("Try Home, Configuration, Services, Diagnostics and customizable Gauges with a simulated vehicle.").foregroundStyle(.secondary); Button("Launch Simulator") { model.launchSimulator() }.controlSize(.large) }
            }
            card("At a glance", symbol: "checkmark.shield") { HStack { small("Vehicles", "\(model.profiles.count) profiles"); small("USB drives", "\(model.drives.count) connected"); small("Discovery", "\(model.imports.count) archived") }; Divider(); Label(model.components, systemImage: "shippingbox").font(.caption).foregroundStyle(.secondary) }
            if let latest = model.imports.first { importCard(latest) }
            card("Qualification stays visible", symbol: "info.circle") { Text("The Mac workflow and simulator are locally tested. Native APIM access, original OBDLink MX communication and the SYNC notification path still need physical qualification. Simulator success never enables a vehicle operation.").font(.callout).foregroundStyle(.secondary) }
        }
    }
    private var usb: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("One drive. One clear next step.", "USB insertion and returned results are detected automatically while Manager is running.")
            HStack { Text("Vehicle").foregroundStyle(.secondary); Picker("Vehicle profile", selection: $model.selectedProfile) { ForEach(model.profiles.indices, id: \.self) { i in Text(model.profiles[i]["model"] as? String ?? "Vehicle").tag(model.profiles[i]["id"] as? String ?? "") } }.labelsHidden().frame(maxWidth: 350) }
            if let pass = (model.state["next_passes"] as? [[String: Any]])?.first(where: { $0["profile"] as? String == model.selectedProfile }) {
                Text(pass["reason"] as? String ?? "").font(.callout).foregroundStyle(.secondary)
            }
            if model.drives.isEmpty {
                card("Insert a spare USB drive", symbol: "externaldrive.badge.plus") { Text("Manager will show its name, capacity, filesystem and recommended action. Internal disks and disk images cannot be preparation targets.").foregroundStyle(.secondary) }
            }
            ForEach(Array(model.drives.enumerated()), id: \.offset) { _, drive in driveCard(drive) }
            Button(model.drive?["needs_format"] as? Bool == true ? "Erase and Prepare Discovery USB…" : "Prepare Discovery USB") { model.prepareUSB() }.buttonStyle(.borderedProminent).tint(.teal).controlSize(.large).disabled(model.busy || model.drive?["eligible"] as? Bool != true || model.selectedProfile.isEmpty)
            if let ready = model.ready {
                card("Ready for the vehicle", symbol: "checkmark.circle.fill") { Text(ready["instructions"] as? String ?? "").fixedSize(horizontal: false, vertical: true); Label("The drive has been safely ejected", systemImage: "eject.fill").foregroundStyle(.teal) }
            }
            card("The first vehicle pass", symbol: "car") { Text("Park, set the parking brake, keep the engine running outdoors and allow SYNC to start. Insert the prepared USB. Leave the original MX unplugged. Follow the SYNC progress and its final completion dialog; there is no three-minute completion timer."); Text("An existing FMods Installer is required to execute USB scripts. Installed Tools and graphical behavior cannot be confirmed from the Mac before the first pass. Manager does not re-jailbreak, flash firmware, or bundle unlicensed FMods components.").font(.caption).foregroundStyle(.secondary) }
        }
    }
    private func driveCard(_ drive: [String: Any]) -> some View {
        let id = drive["device"] as? String ?? ""
        return card(drive["name"] as? String ?? id, symbol: "externaldrive") {
            HStack { small("Capacity", bytes(drive["capacity"])); small("Partition scheme", drive["scheme"] as? String ?? "Unknown"); small("Device", id) }
            ForEach((drive["volumes"] as? [[String: Any]] ?? []).indices, id: \.self) { index in
                let volume = (drive["volumes"] as? [[String: Any]] ?? [])[index]
                Text("\(volume["name"] as? String ?? "Volume") · \(volume["filesystem_label"] as? String ?? volume["filesystem"] as? String ?? "Unknown") · \(bytes(volume["free"])) available").font(.callout).foregroundStyle(.secondary)
            }
            Text(drive["eligible"] as? Bool == true ? drive["compatibility"] as? String ?? "" : drive["reason"] as? String ?? "Unavailable").font(.caption).foregroundStyle(.secondary)
            Text(drive["recommendation"] as? String ?? "").font(.callout)
            Label("\((drive["results"] as? [String] ?? []).count) discovery result folder(s)", systemImage: "doc.text").font(.caption).foregroundStyle(.secondary)
            HStack { Label(drive["existing_package"] as? Bool == true ? "Existing package preserved" : "No existing FMods package", systemImage: "shippingbox"); Spacer(); Button(model.selectedDevice == id ? "Selected" : "Use This Drive") { model.selectedDevice = id }.disabled(drive["eligible"] as? Bool != true) }.font(.caption)
        }
    }
    private var vehicles: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("A home for every vehicle.", "Preparations bind each collection to its selected vehicle. Returned filenames cannot change that association.")
            ForEach(model.profiles.indices, id: \.self) { i in
                let profile = model.profiles[i]
                card(profile["name"] as? String ?? "Vehicle", symbol: "car") { Text(profile["model"] as? String ?? ""); Text("Native and original MX transports remain unqualified until evidence establishes each capability.").font(.caption).foregroundStyle(.secondary); Button("Use for Discovery") { model.selectedProfile = profile["id"] as? String ?? ""; model.section = "USB Preparation" } }
            }
            card("Add a vehicle", symbol: "plus.circle") { TextField("Name", text: $newName); TextField("Model and year", text: $newModel); Button("Save Vehicle") { model.saveProfile(name: newName, model: newModel); newName = ""; newModel = "" }.disabled(newName.isEmpty || newModel.isEmpty) }
        }
    }
    private var emulator: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Develop without the driveway.", "Application simulation, QNX runtime compatibility and APIM hardware emulation are separate environments.")
            card("Application simulator", symbol: "display") { Text("Bundled and ready. Both reference profiles, failure scenarios, configuration backups, deterministic replay and the five touchscreen menus."); Button("Launch Simulator") { model.launchSimulator() }.buttonStyle(.borderedProminent).tint(.teal); Button("Open Standalone Simulator") { model.openStandaloneSimulator() }; Button("Replay Sensor Recording…") { model.chooseReplay() }; Text(model.simulatorStatus).font(.caption).foregroundStyle(.secondary) }
            card("Matching QNX runtime", symbol: "cpu") { Text("Manager records the discovered QNX version and architecture in the development handoff. A lawful matching compiler/runtime image is required before target binaries can run. No proprietary image is downloaded.").foregroundStyle(.secondary) }
            card("APIM hardware emulation", symbol: "memorychip") { Text("No Ford APIM board model is implemented. QEMU availability does not establish CIP/VIP, graphics, CAN or Bluetooth hardware fidelity.").foregroundStyle(.secondary); Button("Inspect Emulator Environments") { model.inspectEmulation() }.disabled(model.busy) }
        }
    }
    private var installation: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Deploy the right package.", "Manager selects packages using measured target evidence and operation-specific qualification.")
            card("Portable SyncScan application", symbol: "app.connected.to.app.below.fill") { Text("The production C99 application and shared state engine build on this Mac. Native QNX graphics and live vehicle adapters remain unqualified."); Button("Build Portable SyncScan and Simulator") { model.buildNativeProducts() }.disabled(model.busy) }
            card("Start with target discovery", symbol: "checklist") { Text("Native SyncScan installation needs the actual QNX ABI, graphics libraries, supported launch path and recovery procedure. These are not inferred from a simulator."); Button("Prepare Discovery USB") { model.section = "USB Preparation" } }
            ForEach((model.state["catalog"] as? [[String: Any]] ?? []).indices, id: \.self) { i in
                let item = (model.state["catalog"] as? [[String: Any]] ?? [])[i]
                HStack { Label(item["kind"] as? String ?? "Package", systemImage: item["available"] as? Bool == true ? "checkmark.circle" : "lock"); Spacer(); Text(item["available"] as? Bool == true ? "Available" : "Awaiting qualification").font(.caption).foregroundStyle(.secondary) }.padding(.vertical, 5)
            }
        }
    }
    private var updates: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Maintain with confidence.", "Application maintenance never runs vehicle coding, module programming or service routines.")
            card("SyncScan Manager 0.3.1", symbol: "shippingbox") { Text(model.components).foregroundStyle(.secondary); Button("Verify Bundled Components") { model.verifyComponents() }; Button("Repair / Apply Validated Local Build") { model.repairApplication() }; Text("Local builds are signature-checked before replacement. Vehicle application and definition updates remain gated by discovered target compatibility.").font(.caption).foregroundStyle(.secondary) }
            card("Deployment history", symbol: "clock.arrow.circlepath") { if model.preparations.isEmpty { Text("No USB preparations yet").foregroundStyle(.secondary) }; ForEach(model.preparations.indices, id: \.self) { i in let p = model.preparations[i]; HStack { Text("Discovery"); Spacer(); Text(p["state"] as? String ?? "Unknown").foregroundStyle(.secondary); Text(p["created"] as? String ?? "").font(.caption2) } } }
        }
    }
    private var backups: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Keep the original. Understand the change.", "Raw discovery bundles are archived before the USB copy can be reused. Nothing is erased automatically.")
            card("Configuration comparison", symbol: "square.split.2x1") { Text("Compare Owner-downloaded factory and current As-Built XML with VIN association checks. This compares bytes offline; feature semantics, factory originality and restoration suitability are not inferred.").foregroundStyle(.secondary); Button("Compare Configuration Files…") { model.compareAsBuilt() } }
            card("Simulation backups", symbol: "externaldrive.badge.timemachine") { Text("The simulator preserves pre-change snapshots and its transaction journal. Live vehicle configuration backups require a separately qualified read transport.").foregroundStyle(.secondary); Button("Open Simulator") { model.launchSimulator() } }
            ForEach(model.imports.indices, id: \.self) { i in importCard(model.imports[i]) }
        }
    }
    private var reports: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Evidence you can act on.", "Completed, partial and failed collections stay distinct. Reported interfaces are never promoted into transmit authority.")
            if model.imports.isEmpty { card("No verified collections yet", symbol: "doc.text") { Text("Return a prepared discovery USB. Manager validates it, archives its original files and creates the report automatically.").foregroundStyle(.secondary) } }
            ForEach(model.imports.indices, id: \.self) { i in importCard(model.imports[i]) }
            ForEach(model.reviews.indices, id: \.self) { i in
                let review = model.reviews[i]
                card("Collection needs review", symbol: "exclamationmark.triangle") { Text(review["reason"] as? String ?? "Collection could not be verified"); Text("Original data is preserved. No capability qualification was granted.").font(.caption).foregroundStyle(.secondary); Button("View Failure Report") { if let runtime = model.runtime, let path = review["path"] as? String, let data = try? Data(contentsOf: runtime.home.appendingPathComponent(path)) { model.reportText = prettyJSON(data); model.showingReport = true } } }
            }
            Button("Continue Development") { model.continueDevelopment() }.disabled(model.state["handoff"] as? String == nil)
        }
    }
    private func importCard(_ report: [String: Any]) -> some View {
        card(report["vehicle"] as? String ?? "Discovery report", symbol: "doc.text.magnifyingglass") {
            HStack { Text((report["state"] as? String ?? "Unknown").capitalized).font(.caption.weight(.semibold)); Spacer(); Text(report["created"] as? String ?? "").font(.caption2).foregroundStyle(.secondary) }
            Text(report["summary"] as? String ?? "")
            Text("\(report["failed_probes"] as? Int ?? 0) unavailable or failed inventory checks · live vehicle access remains unqualified").font(.caption).foregroundStyle(.secondary)
            let system = report["system"] as? [String: Any] ?? [:]
            Text("\(system["os"] as? String ?? "OS unknown") · \(system["release"] as? String ?? "Version unknown") · \(system["architecture"] as? String ?? "Architecture unknown")").font(.caption).foregroundStyle(.secondary)
            Button("View Diagnostic Report") { model.openReport(report) }
        }
    }
    private var activity: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Every step, accounted for.", "Preparation, import and maintenance activity survives application restarts.")
            if model.history.isEmpty { Text("Activity will appear here as you prepare a drive or import discovery.").foregroundStyle(.secondary) }
            ForEach(model.history.indices, id: \.self) { i in let event = model.history[i]; card(event["title"] as? String ?? "Activity", symbol: "clock") { Text(event["detail"] as? String ?? "").font(.callout); Text(event["created"] as? String ?? "").font(.caption2).foregroundStyle(.secondary) } }
        }
    }
    private var settings: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Ready when you are.", "Bundled components, optional background imports and precise troubleshooting.")
            card("Automatic imports", symbol: "externaldrive.badge.checkmark") { Text("USB detection uses native Disk Arbitration events while Manager is open. There is no permanent polling loop.").foregroundStyle(.secondary); Toggle("Import when Manager is closed / at login", isOn: Binding(get: { model.background }, set: { model.setBackground($0) })); Text("Optional login helper. macOS may require Login Items approval. Disabling it leaves foreground automatic import available.").font(.caption).foregroundStyle(.secondary) }
            card("Bundled prerequisites", symbol: "shippingbox") { Text(model.components).font(.callout); Button("Verify Runtime and Native Core") { model.verifyComponents() }; Button("Repair / Apply Validated Local Build") { model.repairApplication() } }
            card("Advanced troubleshooting", symbol: "wrench.and.screwdriver") { Text("Application support: \(model.state["storage"] as? String ?? "Initializing")").font(.caption).textSelection(.enabled); Text("Repository: \(model.runtime?.repository.path ?? "Unavailable")").font(.caption).textSelection(.enabled); Button("View Development Handoff") { model.showHandoff() }.disabled(model.state["handoff"] as? String == nil); Button("View Continuation Log") { model.showContinuationLog() }; Text("No active Codex-session injection is assumed. Continue Development uses the installed CLI only after an explicit action; imports remain durable without Codex running.").font(.caption).foregroundStyle(.secondary) }
        }
    }
}
