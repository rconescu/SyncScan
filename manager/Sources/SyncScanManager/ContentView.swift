import SwiftUI
import WebKit
import ManagerShared

struct ContentView: View {
    @EnvironmentObject var model: ManagerModel
    @State private var newName = ""
    @State private var newModel = ""
    @State private var onboardingVIN = ""
    @State private var changeSearch = ""
    @State private var changeModule = "All modules"
    @State private var changeOperation = "All operations"
    @State private var changeState = "All outcomes"
    @State private var knowledgeQuery = ""
    @State private var knowledgePlatform = ""
    @State private var knowledgeModule = ""
    @State private var knowledgeHardware = ""
    @State private var knowledgeFirmware = ""
    private let sections = [("Home", "house"), ("USB Preparation", "externaldrive"), ("Vehicles", "car.2"), ("Emulator", "display"), ("Qualification Center", "checkmark.shield"), ("APIM Digital Twin", "square.stack.3d.up"), ("Knowledge Explorer", "books.vertical"), ("Installation", "square.and.arrow.down"), ("Updates", "arrow.triangle.2.circlepath"), ("Backups", "externaldrive.badge.timemachine"), ("Storage & Recovery", "internaldrive"), ("Reports", "doc.text.magnifyingglass"), ("Activity", "clock"), ("Settings", "gearshape")]
    var body: some View {
        NavigationSplitView {
            VStack(alignment: .leading, spacing: 22) {
                HStack(spacing: 10) { truckMark.resizable().scaledToFit().padding(3).frame(width: 42, height: 42).background(.teal, in: RoundedRectangle(cornerRadius: 11)).accessibilityLabel("SyncScan pickup front"); VStack(alignment: .leading) { Text("SyncScan").font(.title2.bold()); Text("MANAGER").font(.system(size: 9, weight: .semibold)).tracking(3).foregroundStyle(.secondary) } }.padding(.horizontal, 14).padding(.top, 16)
                List(selection: Binding<String?>(get: { model.section }, set: { if let value = $0 { model.section = value } })) {
                    ForEach(sections, id: \.0) { item in Label { Text(item.0) } icon: { if item.0 == "Vehicles" { truckMark.resizable().scaledToFit().frame(width: 20, height: 20) } else { Image(systemName: item.1) } }.tag(item.0).padding(.vertical, 4) }
                }.listStyle(.sidebar)
                VStack(alignment: .leading, spacing: 5) { Label("Your data stays on this Mac", systemImage: "lock.shield").font(.caption); Text("Discovery and simulation · v0.7.0").font(.caption2).foregroundStyle(.secondary) }.padding(18)
            }.navigationSplitViewColumnWidth(min: 200, ideal: 218, max: 260)
        } detail: {
            VStack(spacing: 0) {
                if model.busy {
                    VStack(alignment: .leading, spacing: 7) { Text(model.activity).font(.callout); if model.progressIsDeterminate { ProgressView(value: model.completed, total: model.total) } else { ProgressView().progressViewStyle(.linear) } }.padding(16).background(.quaternary.opacity(0.4))
                }
                if !model.message.isEmpty {
                    HStack(alignment: .top) { Image(systemName: model.failed ? "exclamationmark.triangle.fill" : "checkmark.circle.fill").foregroundStyle(model.failed ? Color.orange : Color.teal); Text(model.message).font(.callout).textSelection(.enabled); Spacer(); Button { model.message = "" } label: { Image(systemName: "xmark") }.buttonStyle(.plain).accessibilityLabel("Dismiss message") }.padding(16).background(model.failed ? Color.orange.opacity(0.08) : Color.teal.opacity(0.08))
                }
                if !model.providerNotice.isEmpty {
                    HStack(alignment: .top) { Image(systemName: "shippingbox").foregroundStyle(.secondary); Text(model.providerNotice).font(.callout).textSelection(.enabled); Spacer(); Button { model.providerNotice = "" } label: { Image(systemName: "xmark") }.buttonStyle(.plain).accessibilityLabel("Dismiss package notice") }.padding(16).background(Color.teal.opacity(0.06))
                }
                if model.section == "Emulator" { emulatorModePicker.padding(12) }
                if model.section == "Emulator", model.emulatorMode == .application, let url = model.simulatorURL {
                    simulatorScopeControls.padding(.horizontal, 12).padding(.top, 6)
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
        case "Qualification Center": qualificationCenter
        case "APIM Digital Twin": digitalTwin
        case "Knowledge Explorer": knowledgeExplorer
        case "Installation": installation
        case "Updates": updates
        case "Backups": backups
        case "Reports": reports
        case "Storage & Recovery": storageAndRecovery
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
                card("Explore the touchscreen", symbol: "display") { Text("Try Configuration, Services, Diagnostics, Gauges and Radio Enhancements with a simulated vehicle.").foregroundStyle(.secondary); Button("Launch Simulator") { model.launchSimulator() }.controlSize(.large) }
            }
            card("At a glance", symbol: "checkmark.shield") { HStack { small("Vehicles", "\(model.profiles.count) profiles"); small("USB drives", "\(model.drives.count) connected"); small("Discovery", "\(model.imports.count) archived") }; Divider(); Label(model.components, systemImage: "shippingbox").font(.caption).foregroundStyle(.secondary) }
            card("Change History and Recovery", symbol: "clock.arrow.circlepath") { Text("Review storage evidence, previous changes, recovery eligibility and radio capabilities in one place.").foregroundStyle(.secondary); Button("Open Storage & Recovery") { model.section = "Storage & Recovery" } }
            HStack(alignment: .top, spacing: 20) {
                card("APIM Digital Twin", symbol: "square.stack.3d.up") { Text("Turn returned metadata into a versioned replication plan, resolve exact authorized packages and inspect fidelity limits.").foregroundStyle(.secondary); Button("Open APIM Digital Twin") { model.section = "APIM Digital Twin" } }
                card("Ford Knowledge Base", symbol: "books.vertical") { Text("Explore source-attributed configuration and diagnostic research, conflicts and qualification without applying unverified changes.").foregroundStyle(.secondary); Button("Open Knowledge Explorer") { model.section = "Knowledge Explorer" } }
            }
            if let latest = model.imports.first { importCard(latest) }
            card("Qualification Center", symbol: "checkmark.shield") { Text("Review host, simulator and actual ARM guest evidence, or run the isolated offline production qualification pipeline.").foregroundStyle(.secondary); Button("Open Qualification Center") { model.section = "Qualification Center" } }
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
            Text("Preparation asks you to authorize bounded cleanup of this collection's own USB and RAM scratch files. Internal storage cleanup is skipped until a specific procedure is qualified.").font(.caption).foregroundStyle(.secondary)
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
            vehicleOnboarding
            factoryConfigurationCache
        }
    }
    private var vehicleOnboarding: some View {
        card("Official vehicle records", symbol: "doc.text.magnifyingglass") {
            Text("Associate manufacturer identification and available factory records with a vehicle profile. This works across vehicle models; current modules, firmware and configuration still require physical evidence.").foregroundStyle(.secondary)
            Picker("Vehicle profile", selection: $model.selectedProfile) {
                ForEach(model.profiles.indices, id: \.self) { index in
                    Text(model.profiles[index]["model"] as? String ?? "Vehicle").tag(model.profiles[index]["id"] as? String ?? "")
                }
            }.frame(maxWidth: 420).disabled(model.busy).onChange(of: model.selectedProfile) { _, _ in onboardingVIN = "" }
            SecureField("17-character VIN", text: $onboardingVIN).textFieldStyle(.roundedBorder).frame(maxWidth: 420).disabled(model.busy)
            Text("The VIN is private and is not saved in this input. An explicit authorization identifies the official destinations before it is sent. It is cleared from this field after authorization.").font(.caption).foregroundStyle(.secondary)
            HStack {
                Button("Look Up Official Records…") { if model.onboardVehicle(vin: onboardingVIN) { onboardingVIN = "" } }.buttonStyle(.borderedProminent).tint(.teal).disabled(model.busy || model.selectedProfile.isEmpty || onboardingVIN.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                Button("Read Saved Evidence") { model.inspectVehicleOnboarding() }.disabled(model.busy || model.selectedProfile.isEmpty)
                if !onboardingVIN.isEmpty { Button("Clear VIN") { onboardingVIN = "" } }
            }
            HStack { Button("Open Official Motorcraft") { model.openOfficialMotorcraft() }; Text("Complete any required sign-in or terms review directly with Ford.").font(.caption).foregroundStyle(.secondary) }
            Text("Manufacturer decode identifies reported build attributes. Factory As-Built is a baseline, historical records describe a past observation, and neither proves the vehicle's current configuration. A website account gate is reported rather than bypassed.").font(.caption).foregroundStyle(.secondary)
            if model.vehicleOnboardingProfile == model.selectedProfile && !model.vehicleOnboardingReport.isEmpty {
                Divider()
                reportFacts(model.vehicleOnboardingReport.filter { ["status", "profile", "summary", "homeprofile", "current_configuration_status"].contains($0.key) })
                ForEach(["vpic", "factory", "manufacturer", "historical", "current", "blockers", "limitations"], id: \.self) { key in
                    if let evidence = model.vehicleOnboardingReport[key] {
                        DisclosureGroup(key == "vpic" ? "NHTSA manufacturer identification" : key.capitalized) {
                            Text(labJSON(evidence)).font(.system(.caption, design: .monospaced)).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading).padding(.top, 8)
                        }
                    }
                }
                Button("View Official Evidence Summary") { model.showAssuranceDetail(model.vehicleOnboardingReport) }
            }
        }.onDisappear { onboardingVIN = "" }
    }
    private var factoryConfigurationCache: some View {
        card("Factory configuration cache", symbol: "externaldrive.badge.timemachine") {
            Text("For \(model.profileName). Review cached factory evidence or import an authorized configuration snapshot. The pinned private identity is reused; you do not need to re-enter the VIN.").foregroundStyle(.secondary)
            HStack {
                Button("Review Factory Cache") { model.inspectFactoryCache() }.disabled(model.busy || model.selectedProfile.isEmpty)
                Button("Import Authorized Snapshot…") { model.importFactorySnapshot() }.disabled(model.busy || model.selectedProfile.isEmpty)
            }
            Text("Ford AB/XML files are checked against the selected profile's embedded VIN. ABT exports lack verified VIN association and remain Owner-selected reference snapshots. Factory baseline, current configuration and historical observations stay separate.").font(.caption).foregroundStyle(.secondary)
            if model.factoryCacheProfile == model.selectedProfile && !model.factoryCacheReport.isEmpty {
                let report = model.factoryCacheReport
                Divider()
                Text((report["status"] as? String ?? "Unavailable").replacingOccurrences(of: "-", with: " ").capitalized).font(.headline)
                if let kind = report["baseline_kind"] as? String { Text(kind) }
                if let message = report["message"] as? String { Text(message).foregroundStyle(.secondary) }
                if let checksum = report["checksum_validation"] as? String { Text("Checksum: \(checksum)").font(.callout) }
                if let retrieved = (report["retrieved_at"] as? NSNumber)?.doubleValue {
                    Text("Archived \(Date(timeIntervalSince1970: retrieved).formatted(date: .abbreviated, time: .shortened)) · Review interval: \(report["review_interval_days"] as? Int ?? 180) days").font(.caption).foregroundStyle(.secondary)
                }
                if ["stale-review-required", "clock-untrusted", "cache-invalid"].contains(report["status"] as? String ?? "") {
                    Label("This baseline requires review before a new factory-data deployment.", systemImage: "exclamationmark.triangle").font(.callout)
                }
                DisclosureGroup("Archive identity, provenance and validation") {
                    reportFacts(report.filter { ["source", "format", "block_count", "module_count", "association", "source_sha256", "clock_confidence", "factory_originality_verified", "checksum_execution_qualified", "factory_deployment_available"].contains($0.key) })
                }
                Button("View Factory Cache Report") { model.showAssuranceDetail(report) }
            }
            Text("Unknown checksum profiles remain unqualified. Imported bytes can support offline comparison; they do not enable configuration writes or restoration. Account sign-in remains in the official Ford browser workflow above.").font(.caption).foregroundStyle(.secondary)
        }
    }
    private var emulator: some View {
        VStack(alignment: .leading, spacing: 22) {
            if model.emulatorMode == .application {
                heading("Develop without the driveway.", "The application simulator executes shared production code with deterministic synthetic hardware.")
                card("Application Simulator", symbol: "display") {
                    Text("Vehicle profiles, deterministic failure scenarios, configuration backups, recorded replay and the six touchscreen menus.")
                    simulatorScopeControls
                    Button("Launch Simulator") { model.launchSimulator() }.buttonStyle(.borderedProminent).tint(.teal)
                    Button("Open Standalone Simulator") { model.openStandaloneSimulator() }
                    Button("Replay Sensor Recording…") { model.chooseReplay() }
                    Text(model.simulatorStatus).font(.caption).foregroundStyle(.secondary)
                }
                card("Qualification stays separate", symbol: "checkmark.shield") { Text("Full-vehicle models exercise diagnostic logic. APIM-only models exercise radio storage and lifecycle without virtual external ECUs. Neither executes QNX, factory SYNC nor actual FMods. Select QNX Virtual Lab to inspect genuine guest execution evidence, or APIM Digital Twin for vehicle-specific replication plans.").foregroundStyle(.secondary); Button("Inspect Generic Hardware Model") { model.inspectEmulation() }.disabled(model.busy) }
            } else if model.emulatorMode == .qnxLab {
                VirtualLabView(model: model.virtualLab, blocked: model.busy && !model.virtualLab.busy, inspect: { model.inspectVirtualLab() }, qualify: { model.inspectVirtualLab(qualify: true) })
            } else { digitalTwin }
        }
    }
    private var emulatorModePicker: some View {
        Picker("Environment", selection: $model.emulatorMode) {
            ForEach(EmulatorMode.allCases) { mode in Text(mode.title).tag(mode) }
        }.pickerStyle(.segmented).disabled(model.busy).onChange(of: model.emulatorMode) { _, _ in model.changeEmulatorMode() }
    }
    private var simulatorScopeControls: some View {
        HStack {
            Picker("Scope", selection: $model.simulatorAPIMOnly) { Text("Full vehicle").tag(false); Text("APIM only").tag(true) }.frame(maxWidth: 270).onChange(of: model.simulatorAPIMOnly) { _, _ in model.changeSimulatorScope() }
            if model.simulatorAPIMOnly { Picker("Environment", selection: $model.simulatorEnvironment) { Text("Stock model").tag("stock"); Text("Homebrew model").tag("homebrew") }.frame(maxWidth: 260).onChange(of: model.simulatorEnvironment) { _, _ in model.changeSimulatorScope() } }
        }.disabled(model.busy)
    }
    private var qualificationCenter: some View {
        QualificationCenterView(report: model.qualificationReport, busy: model.busy,
                                memoryMiB: $model.qualificationMemoryMiB, cpus: $model.qualificationCPUs,
                                inspect: { model.inspectQualification() }, qualify: { model.inspectQualification(run: true) },
                                advanced: { model.showAssuranceDetail(model.qualificationReport) })
    }
    private var offlineDeployment: some View {
        card("Offline deployment packages", symbol: "shippingbox") {
            Text("Manager performs internet-dependent acquisition on this Mac. The radio receives a verified vehicle-specific USB bundle and uses supported functions without internet. Factory Wi-Fi, phone, CarPlay and Android Auto behavior are not modified.").foregroundStyle(.secondary)
            Picker("Vehicle profile", selection: $model.selectedProfile) {
                ForEach(model.profiles.indices, id: \.self) { index in
                    Text(model.profiles[index]["model"] as? String ?? "Vehicle").tag(model.profiles[index]["id"] as? String ?? "")
                }
            }.frame(maxWidth: 420).disabled(model.busy)
            Picker("Update category", selection: $model.offlineCategory) {
                Text("Application").tag("application")
                Text("Vehicle profile").tag("vehicle-profile")
                Text("Factory As-Built").tag("factory-asbuilt")
                Text("Knowledge database").tag("knowledge")
                Text("Diagnostic definitions").tag("diagnostics")
                Text("Service definitions").tag("services")
                Text("Gauge definitions").tag("gauges")
                Text("Recovery package").tag("recovery")
            }.frame(maxWidth: 420).disabled(model.busy)
            Button("Review Offline Deployment Plan") { model.prepareOfflinePlan() }.disabled(model.busy || model.selectedProfile.isEmpty)
            Text("Independent updates can avoid reinstalling the application. Package authentication, exact vehicle association, schema compatibility, peak staging capacity and recovery requirements remain mandatory. Constructing or signing a package does not qualify a physical radio installation.").font(.caption).foregroundStyle(.secondary)
            if model.offlinePlanProfile == model.selectedProfile && !model.offlinePlan.isEmpty {
                Divider()
                reportFacts(model.offlinePlan.filter { ["status", "category", "schema_version", "signed", "deployment_ready", "physical_execution", "summary"].contains($0.key) })
                ForEach(["authentication", "trust", "compatibility", "storage", "staging", "recovery", "requirements", "blockers", "limitations"], id: \.self) { key in
                    if let value = model.offlinePlan[key] { DisclosureGroup(key.capitalized) { Text(labJSON(value)).font(.system(.caption, design: .monospaced)).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading).padding(.top, 8) } }
                }
                Button("Advanced Offline Plan") { model.showAssuranceDetail(model.offlinePlan) }
            }
        }
    }
    private var installation: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Deploy the right package.", "Manager selects packages using measured target evidence and operation-specific qualification.")
            offlineDeployment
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
            card("SyncScan Manager 0.7.0", symbol: "shippingbox") { Text(model.components).foregroundStyle(.secondary); Button("Verify Bundled Components") { model.verifyComponents() }; Button("Repair / Apply Validated Local Build") { model.repairApplication() }; Text("Local builds are signature-checked before replacement. Vehicle application and definition updates remain gated by discovered target compatibility.").font(.caption).foregroundStyle(.secondary) }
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
    private var storageAndRecovery: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Protect space. Preserve the way back.", "Storage evidence, change history and recovery plans stay distinct from physical qualification.")
            HStack {
                Button("Inspect Storage and Recovery") { model.inspectStorageAndRecovery() }.buttonStyle(.borderedProminent).tint(.teal).disabled(model.busy)
                if !model.assuranceReport.isEmpty { Button("Advanced Report") { model.showAssuranceDetail(model.assuranceReport) } }
            }
            storageInventory
            card("Storage safeguards and release budget", symbol: "checkmark.shield") {
                Text("Each partition needs its own qualified reserve. Installation planning includes extraction, replacement, recovery, journal and peak simultaneous use. Unknown layouts cannot authorize target writes.").foregroundStyle(.secondary)
                reportFacts(model.assuranceReport["policy"] as? [String: Any] ?? [:])
                reportFacts(model.assuranceReport["budgets"] as? [String: Any] ?? [:])
            }
            optimizationRecommendations
            changeHistory
            recoveryPlanning
            card("Audio hardware and Radio Enhancements", symbol: "slider.horizontal.3") {
                Text("Factory preset selection and adjustable equalization are separate capabilities. Controls need matching amplifier, source, gain limits and a qualified restore path. Advanced adjustment stays locked outside verified Park.").foregroundStyle(.secondary)
                reportFacts(model.assuranceReport["audio"] as? [String: Any] ?? [:])
                if model.assuranceReport["audio"] == nil { Text("No measured audio hardware report is available yet.").font(.caption).foregroundStyle(.secondary) }
            }
        }
    }
    private var storageInventory: some View {
        let storage = model.assuranceReport["storage"] as? [String: Any] ?? [:]
        let partitions = storage["partitions"] as? [[String: Any]] ?? []
        return card("Storage Manager", symbol: "internaldrive") {
            if partitions.isEmpty { Text("No measured partition inventory is available yet. Return the revised discovery USB to inspect this vehicle's storage.").foregroundStyle(.secondary) }
            ForEach(partitions.indices, id: \.self) { i in
                let partition = partitions[i]
                VStack(alignment: .leading, spacing: 7) {
                    Text(partition["mount"] as? String ?? partition["path"] as? String ?? partition["name"] as? String ?? "Observed partition").font(.subheadline.bold())
                    reportFacts(partition)
                }
                if i + 1 < partitions.count { Divider() }
            }
        }
    }
    private var optimizationRecommendations: some View {
        let recommendations = model.assuranceReport["optimization"] as? [[String: Any]] ?? []
        return card("Storage optimization", symbol: "list.bullet.clipboard") {
            Text("Recommendations describe expected functionality and restoration requirements. Estimated savings are not measured recovered space. Factory packages are never removed automatically.").foregroundStyle(.secondary)
            ForEach(recommendations.indices, id: \.self) { i in
                let item = recommendations[i]
                VStack(alignment: .leading, spacing: 6) {
                    Text(item["title"] as? String ?? "Recommendation").font(.subheadline.bold())
                    Text(item["description"] as? String ?? "").font(.callout)
                    Text(item["reason"] as? String ?? item["status"] as? String ?? "Awaiting qualification").font(.caption).foregroundStyle(.secondary)
                    Button("Review Recommendation") { model.showAssuranceDetail(item) }
                }
                if i + 1 < recommendations.count { Divider() }
            }
            if recommendations.isEmpty { Text("Inspect storage and recovery to load the evidence-based catalog.").font(.caption).foregroundStyle(.secondary) }
        }
    }
    private var changeHistory: some View {
        let history = model.assuranceReport["history"] as? [[String: Any]] ?? []
        let modules = Array(Set(history.compactMap { $0["module"] as? String })).sorted()
        let operations = Array(Set(history.compactMap { $0["operation"] as? String })).sorted()
        let outcomes = Array(Set(history.compactMap { $0["state"] as? String ?? $0["status"] as? String })).sorted()
        let filtered = history.filter { event in
            let module = event["module"] as? String ?? ""
            let operation = event["operation"] as? String ?? ""
            let outcome = event["state"] as? String ?? event["status"] as? String ?? ""
            let text = [event["description"] as? String ?? "", module, operation, outcome].joined(separator: " ")
            return (changeSearch.isEmpty || text.localizedCaseInsensitiveContains(changeSearch)) && (changeModule == "All modules" || module == changeModule) && (changeOperation == "All operations" || operation == changeOperation) && (changeState == "All outcomes" || outcome == changeState)
        }
        return card("Change History and Undo", symbol: "clock.arrow.circlepath") {
            TextField("Search changes", text: $changeSearch)
            HStack {
                Picker("Module", selection: $changeModule) { Text("All modules").tag("All modules"); ForEach(modules, id: \.self) { Text($0).tag($0) } }
                Picker("Operation", selection: $changeOperation) { Text("All operations").tag("All operations"); ForEach(operations, id: \.self) { Text($0).tag($0) } }
                Picker("Outcome", selection: $changeState) { Text("All outcomes").tag("All outcomes"); ForEach(outcomes, id: \.self) { Text($0).tag($0) } }
            }
            if history.isEmpty { Text("No archived production transactions are available. Simulator history stays explicitly simulated. Undo restores a recorded previous state; factory restoration is a separate operation.").foregroundStyle(.secondary) }
            ForEach(filtered.indices, id: \.self) { i in
                let event = filtered[i]
                HStack(alignment: .top) {
                    VStack(alignment: .leading, spacing: 5) {
                        Text(event["description"] as? String ?? event["operation"] as? String ?? "Recorded change").font(.subheadline.bold())
                        Text("\(event["module"] as? String ?? "Target recorded in advanced view") · \(event["state"] as? String ?? event["status"] as? String ?? "Outcome unavailable")").font(.caption).foregroundStyle(.secondary)
                        Text(event["timestamp"] as? String ?? event["created"] as? String ?? "Clock confidence recorded in transaction").font(.caption2).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Button("Review Change and Recovery") { model.showAssuranceDetail(event) }
                }
            }
            if !history.isEmpty && filtered.isEmpty { Text("No changes match these filters.").foregroundStyle(.secondary) }
        }
    }
    private var recoveryPlanning: some View {
        card("SyncScan Rescue", symbol: "lifepreserver") {
            Text("Independent recovery must be qualified before radio installation or factory integration. The current rescue plan records compatibility and evidence requirements; it does not authorize physical restoration.").foregroundStyle(.secondary)
            reportFacts(model.assuranceReport["recovery"] as? [String: Any] ?? [:])
            Picker("Vehicle profile", selection: $model.selectedProfile) { ForEach(model.profiles.indices, id: \.self) { i in Text(model.profiles[i]["model"] as? String ?? "Vehicle").tag(model.profiles[i]["id"] as? String ?? "") } }.frame(maxWidth: 420)
            Picker("USB drive", selection: $model.selectedDevice) { Text("Select external USB").tag(""); ForEach(model.drives.indices, id: \.self) { i in Text(model.drives[i]["name"] as? String ?? "USB").tag(model.drives[i]["device"] as? String ?? "") } }.frame(maxWidth: 420)
            Button("Prepare Rescue Audit USB") { model.prepareUSB(kind: "rescue-audit") }.disabled(model.busy || model.selectedProfile.isEmpty || model.selectedDevice.isEmpty)
            Button("Prepare SyncScan Rescue Plan") { model.prepareRescuePlan() }.disabled(model.busy || model.selectedProfile.isEmpty)
            Text("USB recovery depends on QNX, USB services and the supported installer still running. It cannot repair failed eMMC, hardware or an unbootable operating system.").font(.caption).foregroundStyle(.secondary)
        }
    }
    @ViewBuilder private func reportFacts(_ values: [String: Any]) -> some View {
        let keys = values.keys.sorted().filter { values[$0] is String || values[$0] is NSNumber }
        ForEach(keys, id: \.self) { key in
            HStack(alignment: .firstTextBaseline) {
                Text(key.replacingOccurrences(of: "_", with: " ").capitalized).font(.caption).foregroundStyle(.secondary)
                Spacer()
                Text(reportValue(values[key], key: key)).font(.callout).multilineTextAlignment(.trailing).textSelection(.enabled)
            }
        }
    }
    private func reportValue(_ value: Any?, key: String) -> String {
        if let number = value as? NSNumber {
            if CFGetTypeID(number) == CFBooleanGetTypeID() { return number.boolValue ? "Yes" : "No" }
            if key.contains("bytes") { return bytes(number) }
            return number.stringValue
        }
        return value as? String ?? "Unavailable"
    }


    private var digitalTwin: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Your APIM. Evidence, assembled.", "Exact package identity, lawful acquisition and measured execution fidelity guide every environment.")
            HStack {
                Button("Inspect Digital Twin") { model.inspectDigitalTwin() }.buttonStyle(.borderedProminent).tint(.teal).disabled(model.busy)
                if !model.twinReport.isEmpty { Button("Advanced Twin Report") { model.showAssuranceDetail(model.twinReport) } }
            }
            twinEnvironmentControls
            if model.twinProfiles.isEmpty {
                card("Awaiting APIM evidence", symbol: "doc.text.magnifyingglass") { Text("Return a discovery USB or inspect existing profiles. Unknown hardware, packages and runtime facts stay unknown; reference vehicles are not hardcoded APIM specifications.").foregroundStyle(.secondary) }
            }
            ForEach(model.twinProfiles.indices, id: \.self) { i in twinProfileCard(model.twinProfiles[i]) }
            card("Shared package storage", symbol: "externaldrive") {
                Text("Content-addressed immutable packages are shared across profiles. Overlays and profile references avoid unnecessary full-image copies. Recovery and reproducibility references protect required objects from garbage collection.").foregroundStyle(.secondary)
                reportFacts(model.twinReport["cache"] as? [String: Any] ?? [:])
                if model.twinReport["cache"] == nil { Text("Inspect Digital Twin to load the measured cache inventory.").font(.caption).foregroundStyle(.secondary) }
            }
            twinProviders
            card("Fidelity is subsystem-specific", symbol: "checkmark.shield") {
                Text("Application simulation, shared production code, target ABI, genuine QNX, partial APIM hardware, factory applications, homebrew execution and physical qualification are separate levels. A downloaded update package is not a bootable OS or evidence of execution.").foregroundStyle(.secondary)
                fidelityEvidence(model.twinReport["fidelity_levels"])
            }
        }
    }
    private var twinEnvironmentControls: some View {
        card("Environment plan", symbol: "square.stack.3d.up") {
            Picker("Vehicle profile", selection: $model.selectedProfile) { ForEach(model.profiles.indices, id: \.self) { i in Text(model.profiles[i]["model"] as? String ?? "Vehicle").tag(model.profiles[i]["id"] as? String ?? "") } }.frame(maxWidth: 420)
            Picker("Environment", selection: $model.twinEnvironment) { Text("Stock").tag("stock"); Text("Homebrew-enabled").tag("homebrew") }.pickerStyle(.segmented).frame(maxWidth: 420)
            Text(model.twinEnvironment == "stock" ? "Stock plans preserve factory installation and signing restrictions. No signature bypass is introduced." : "Homebrew plans model explicitly authorized documented behavior. They do not reproduce a jailbreak exploit or establish physical FMods compatibility.").font(.callout).foregroundStyle(.secondary)
            HStack {
                Button("Build Replication Plan") { model.buildDigitalTwin() }
                Button("Acquire Authorized Packages") { model.buildDigitalTwin(acquire: true) }
            }.disabled(model.busy || model.selectedProfile.isEmpty)
            HStack {
                Button("Import Official Interrogator Log…") { model.importInterrogatorLog() }.disabled(model.busy || model.selectedProfile.isEmpty)
                Button("Import Local Package…") { model.importLocalPackage() }.disabled(model.busy)
            }
            Button("Open Official Syn3 Updater") { model.openOfficialProvider() }
            Text("The official provider manages its own authorization and terms. Use Download Only for approved package acquisition; SyncScan does not accept terms, configure the provider or prepare a vehicle USB automatically. Downloads in the managed provider inbox are detected while Manager is running and indexed as inert, unqualified data.").font(.caption).foregroundStyle(.secondary)
            Text("Interrogator import keeps only allowlisted metadata. Original logs may contain VIN or ESN; raw logs and excluded private fields are not archived or uploaded.").font(.caption).foregroundStyle(.secondary)
            Text("Exact matches are never silently replaced. Missing entitlement, provider authorization or runtime components remain explicit. Downloaded installers never run on the Mac.").font(.caption).foregroundStyle(.secondary)
        }
    }
    private func twinProfileCard(_ profile: [String: Any]) -> some View {
        card(profile["vehicle"] as? String ?? profile["name"] as? String ?? "APIM profile", symbol: "car") {
            reportFacts(profile.filter { ["apim", "apim_model", "sync_version", "qnx_version", "environment", "status", "deployment_ready"].contains($0.key) })
            if let apim = profile["apim"] as? [String: Any] { reportFacts(apim) }
            if let system = profile["system"] as? [String: Any] { reportFacts(system) }
            if let storage = profile["storage"] as? [String: Any] { reportFacts(storage) }
            fidelityEvidence(profile["fidelity"])
            if let missing = profile["missing_components"] as? [String], !missing.isEmpty { Text("Missing: " + missing.joined(separator: "; ")).font(.callout).foregroundStyle(.secondary) }
            if let packages = profile["packages"] as? [[String: Any]] { Text("\(packages.count) package identity record(s). Matching and provenance details are retained in the manifest.").font(.caption) }
            Button("Review Profile and Fidelity") { model.showAssuranceDetail(profile) }
        }
    }
    @ViewBuilder private func fidelityEvidence(_ value: Any?) -> some View {
        if let levels = value as? [[String: Any]] {
            ForEach(levels.indices, id: \.self) { i in
                let level = levels[i]
                VStack(alignment: .leading, spacing: 5) {
                    Text(level["level"] as? String ?? level["name"] as? String ?? "Subsystem evidence").font(.subheadline.bold())
                    Text(level["status"] as? String ?? "Unqualified").font(.callout)
                    if let limitation = level["limitation"] as? String, !limitation.isEmpty { Text(limitation).font(.caption).foregroundStyle(.secondary) }
                }
            }
        } else if let levels = value as? [String] { Text(levels.joined(separator: " · ")).font(.caption) }
        else if let levels = value as? [String: Any] {
            reportFacts(levels)
            ForEach(levels.keys.sorted(), id: \.self) { key in
                if let detail = levels[key] as? [String: Any] { VStack(alignment: .leading, spacing: 5) { Text(key.replacingOccurrences(of: "_", with: " ").capitalized).font(.subheadline.bold()); reportFacts(detail) } }
            }
        }
    }

    private var twinProviders: some View {
        let providers = model.twinReport["providers"] as? [[String: Any]] ?? []
        return card("Package providers", symbol: "shippingbox") {
            Text("Provider access, package license and vehicle entitlement are independent checks. GPL source licensing does not grant hosted API credentials or rights to Ford payloads.").foregroundStyle(.secondary)
            ForEach(providers.indices, id: \.self) { i in
                let provider = providers[i]
                VStack(alignment: .leading, spacing: 5) {
                    Text(provider["name"] as? String ?? provider["id"] as? String ?? "Provider").font(.subheadline.bold())
                    Text(provider["status"] as? String ?? "Authorization unknown").font(.caption)
                    Text(provider["reason"] as? String ?? "").font(.callout).foregroundStyle(.secondary)
                    Button("Review Provider Requirements") { model.showAssuranceDetail(provider) }
                }
            }
            if providers.isEmpty { Text("Inspect Digital Twin to load provider availability and authorization requirements.").font(.caption).foregroundStyle(.secondary) }
        }
    }
    private var knowledgeExplorer: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Understand the definition. Keep the evidence.", "SyncScan Ford Knowledge Base keeps source attribution, applicability, conflicts and qualification together.")
            knowledgeSearchControls
            knowledgeStatistics
            knowledgeDatabaseControls
            knowledgeDefinitionList
            knowledgeSourceList
        }
    }
    private var knowledgeSearchControls: some View {
        card("Search Ford knowledge", symbol: "magnifyingglass") {
            TextField("Feature, module address or keyword", text: $knowledgeQuery).onSubmit { performKnowledgeSearch() }
            HStack { TextField("Platform", text: $knowledgePlatform); TextField("Module", text: $knowledgeModule) }
            HStack { TextField("Module hardware", text: $knowledgeHardware); TextField("Firmware", text: $knowledgeFirmware) }
            Button("Search Knowledge") { performKnowledgeSearch() }.buttonStyle(.borderedProminent).tint(.teal).disabled(model.busy)
            Text("Model year alone does not establish compatibility. Unknown hardware or firmware cannot qualify an operation. Read-only research results never enable a physical write.").font(.caption).foregroundStyle(.secondary)
        }
    }
    private func performKnowledgeSearch() { model.searchKnowledge(query: knowledgeQuery, platform: knowledgePlatform, module: knowledgeModule, hardware: knowledgeHardware, firmware: knowledgeFirmware) }
    private var knowledgeStatistics: some View {
        let statistics = model.knowledgeReport["statistics"] as? [String: Any] ?? [:]
        return card("Coverage and qualification", symbol: "chart.bar") {
            if statistics.isEmpty { Text("Search Knowledge to load current coverage. No definition count or hardware qualification is assumed.").foregroundStyle(.secondary) }
            else {
                HStack(alignment: .top) {
                    small("Normalized", knowledgeCount(statistics, "unique_definitions"))
                    small("Conflicted", knowledgeCount(statistics, "conflicted"))
                    small("Simulator validated", knowledgeCount(statistics, "simulator_validated"))
                    small("Hardware qualified", knowledgeCount(statistics, "hardware_qualified"))
                    small("Production qualified", knowledgeCount(statistics, "production_qualified"))
                }
                reportFacts(statistics.filter { !["unique_definitions", "unique_normalized_definitions", "conflicted", "simulator_validated", "hardware_qualified", "production_qualified"].contains($0.key) })
            }
            Text("Discovered, normalized, conflicting, simulator-validated, hardware-validated and production-qualified records remain distinct. Prohibited operations cannot be enabled by a community entry.").font(.caption).foregroundStyle(.secondary)
        }
    }
    private func knowledgeCount(_ statistics: [String: Any], _ key: String) -> String {
        if let number = statistics[key] as? NSNumber { return number.stringValue }
        return statistics[key] as? String ?? "Unavailable"
    }
    private var knowledgeDatabaseControls: some View {
        card("Local data and compact deployment", symbol: "externaldrive") {
            Picker("Vehicle profile", selection: $model.selectedProfile) { ForEach(model.profiles.indices, id: \.self) { i in Text(model.profiles[i]["model"] as? String ?? "Vehicle").tag(model.profiles[i]["id"] as? String ?? "") } }.frame(maxWidth: 420)
            HStack { Button("Build Research Index") { model.buildKnowledgeDatabase(deployment: false) }; Button("Build Qualified Vehicle Database") { model.buildKnowledgeDatabase(deployment: true) } }.disabled(model.busy || model.selectedProfile.isEmpty)
            Button("Compare VIN-Matched As-Built Files…") { model.compareAsBuilt() }.disabled(model.busy)
            Text("Snapshot comparison is read-only and checks VIN association. A raw difference is not proof of feature behavior or permission to restore it.").font(.caption).foregroundStyle(.secondary)
            Text("The radio receives only compatible, rights-cleared, production-qualified definitions. Raw research, spreadsheets and unrelated vehicle data stay on the Mac. An empty qualified bundle is preferable to an unsupported claim.").font(.caption).foregroundStyle(.secondary)
            Picker("Import source", selection: $model.knowledgeSource) { Text("Select registered source").tag(""); ForEach(model.knowledgeSources.indices, id: \.self) { i in let source = model.knowledgeSources[i]; Text(source["name"] as? String ?? source["id"] as? String ?? "Source").tag(source["id"] as? String ?? "") } }.frame(maxWidth: 540)
            Button("Import Authorized Dataset for Review…") { model.importKnowledge() }.disabled(model.busy || model.knowledgeSource.isEmpty)
            Text("CSV, XLSX, JSON, XML and supported ABT data are validated locally. Imports produce review reports and cannot execute instructions or promote operations automatically.").font(.caption).foregroundStyle(.secondary)
        }
    }
    private var knowledgeDefinitionList: some View {
        LazyVStack(alignment: .leading, spacing: 16) {
            if model.knowledgeDefinitions.isEmpty { Text("No matching definitions are loaded. Search the local index, or review the registered sources and their licensing.").foregroundStyle(.secondary) }
            ForEach(model.knowledgeDefinitions.indices, id: \.self) { i in knowledgeDefinitionCard(model.knowledgeDefinitions[i]) }
        }
    }
    private func knowledgeDefinitionCard(_ definition: [String: Any]) -> some View {
        card(definition["title"] as? String ?? definition["name"] as? String ?? definition["id"] as? String ?? "Definition", symbol: "doc.text.magnifyingglass") {
            reportFacts(definition.filter { ["id", "module", "validation", "state", "security", "confidence", "address", "description"].contains($0.key) })
            if let modules = definition["modules"] as? [String] { Text("Modules: " + modules.joined(separator: ", ")).font(.callout) }
            if let validation = definition["validation"] as? [String: Any] { reportFacts(validation) }
            if let security = definition["security"] as? [String: Any] { reportFacts(security) }
            if let applicability = definition["applicability"] as? [String: Any] {
                reportFacts(applicability)
                ForEach(applicability.keys.sorted(), id: \.self) { key in if let items = applicability[key] as? [String], !items.isEmpty { Text(key.capitalized + ": " + items.joined(separator: ", ")).font(.caption).foregroundStyle(.secondary) } }
            }
            if let dependencies = definition["dependencies"] as? [String], !dependencies.isEmpty { Text("Dependencies: " + dependencies.joined(separator: ", ")).font(.caption) }
            if let conflicts = definition["conflicts"] as? [String], !conflicts.isEmpty { Text("Conflicts: " + conflicts.joined(separator: ", ")).font(.caption).foregroundStyle(.orange) }
            Text("Dependencies, affected masks, multi-module ordering, sources and recovery requirements are retained in the advanced definition. Comparison candidates are correlations, not confirmed feature behavior.").font(.caption).foregroundStyle(.secondary)
            Button("Review Definition, Dependencies and Sources") { model.showAssuranceDetail(definition) }
        }
    }
    private var knowledgeSourceList: some View {
        card("Source registry and rights", symbol: "books.vertical") {
            ForEach(model.knowledgeSources.indices, id: \.self) { i in
                let source = model.knowledgeSources[i]
                VStack(alignment: .leading, spacing: 7) {
                    Text(source["name"] as? String ?? source["id"] as? String ?? "Source").font(.subheadline.bold())
                    reportFacts(source.filter { ["license", "status", "redistribution", "access", "attribution"].contains($0.key) })
                    HStack {
                        Button("Review Source and License") { model.showAssuranceDetail(source) }
                        if let address = source["url"] as? String, let url = URL(string: address), url.scheme == "https", url.user == nil, url.password == nil { Link("Open Source Reference", destination: url) }
                    }
                }
            }
            if model.knowledgeSources.isEmpty { Text("Search Knowledge to load the canonical source registry. Public visibility alone does not establish redistribution permission.").font(.caption).foregroundStyle(.secondary) }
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
