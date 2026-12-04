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
    var settingsOnly = false
    @State private var usbPage = "Discovery"
    @State private var vehiclePage = "Profiles"
    @State private var recoveryPage = "History & Storage"
    private let sections = [("Home", "house"), ("USB Manager", "externaldrive"), ("My Vehicles", "car.2"), ("Backups", "externaldrive.badge.timemachine")]
    @ViewBuilder var body: some View {
        if settingsOnly { ScrollView { VStack(alignment: .leading, spacing: 16) { if !model.message.isEmpty { Text(model.message).foregroundStyle(model.failed ? Color.orange : Color.secondary) }; settings }.padding(28) }.task { model.start() } }
        else { mainWindow }
    }
    private var mainWindow: some View {
        NavigationSplitView {
            VStack(alignment: .leading, spacing: 22) {
                HStack(spacing: 10) { truckMark.resizable().scaledToFit().padding(3).frame(width: 42, height: 42).background(.teal, in: RoundedRectangle(cornerRadius: 11)).accessibilityLabel("SyncScan pickup front"); VStack(alignment: .leading) { Text("SyncScan").font(.title2.bold()); Text("MANAGER").font(.system(size: 9, weight: .semibold)).tracking(3).foregroundStyle(.secondary) } }.padding(.horizontal, 14).padding(.top, 16)
                List(selection: Binding<String?>(get: { model.section }, set: { if let value = $0 { model.section = value } })) {
                    ForEach(sections, id: \.0) { item in Label { Text(item.0) } icon: { if item.0 == "My Vehicles" { truckMark.resizable().scaledToFit().frame(width: 20, height: 20) } else { Image(systemName: item.1) } }.tag(item.0).padding(.vertical, 4) }
                }.listStyle(.sidebar)
                VStack(alignment: .leading, spacing: 5) { Label("Your data stays on this Mac", systemImage: "lock.shield").font(.caption); Text("Vehicle scans · v0.8.0").font(.caption2).foregroundStyle(.secondary) }.padding(18)
            }.navigationSplitViewColumnWidth(min: 200, ideal: 218, max: 260)
        } detail: {
            VStack(spacing: 0) {
                if model.runtime?.qualificationOnly == true { Text("DISPOSABLE DISK-IMAGE QUALIFICATION — isolated test profiles, no physical disk access").font(.caption.bold()).padding(10).frame(maxWidth:.infinity).background(.orange.opacity(0.18)) }
                if model.busy {
                    VStack(alignment: .leading, spacing: 7) { Text(model.activity).font(.callout); if model.progressIsDeterminate { ProgressView(value: model.completed, total: model.total) } else { ProgressView().progressViewStyle(.linear) } }.padding(16).background(.quaternary.opacity(0.4))
                }
                if !model.message.isEmpty {
                    HStack(alignment: .top) { Image(systemName: model.failed ? "exclamationmark.triangle.fill" : "checkmark.circle.fill").foregroundStyle(model.failed ? Color.orange : Color.teal); Text(model.message).font(.callout).textSelection(.enabled); Spacer(); Button { model.message = "" } label: { Image(systemName: "xmark") }.buttonStyle(.plain).accessibilityLabel("Dismiss message") }.padding(16).background(model.failed ? Color.orange.opacity(0.08) : Color.teal.opacity(0.08))
                }
                if !model.providerNotice.isEmpty {
                    HStack(alignment: .top) { Image(systemName: "shippingbox").foregroundStyle(.secondary); Text(model.providerNotice).font(.callout).textSelection(.enabled); Spacer(); Button { model.providerNotice = "" } label: { Image(systemName: "xmark") }.buttonStyle(.plain).accessibilityLabel("Dismiss package notice") }.padding(16).background(Color.teal.opacity(0.06))
                }
                ScrollView { VStack(alignment: .leading, spacing: 24) { content }.padding(32).frame(maxWidth: 1040, alignment: .leading).frame(maxWidth: .infinity, alignment: .topLeading) }.id(model.section + ":" + usbPage + ":" + vehiclePage + ":" + recoveryPage)
            }.background(Color(nsColor: .windowBackgroundColor))
                .navigationTitle(model.section == "Home" ? "SyncScan Manager" : model.section)
                .toolbar { ToolbarItem { Button { model.scan() } label: { Label("Refresh", systemImage: "arrow.clockwise") }.disabled(model.busy) } }
        }
        .frame(minWidth: 1020, minHeight: 700)
        .task { model.start() }
        .sheet(isPresented: Binding(get: { model.formatPlan != nil }, set: { if !$0 { model.cancelFormatting() } })) {
            if let plan=model.formatPlan { DiskFormatConfirmation(disk: plan["disk"] as? [String:Any] ?? [:], previewOnly: model.formatPreviewOnly, filesystem: plan["filesystem"] as? String ?? "FAT32", cancel: { model.cancelFormatting() }, confirm: { model.confirmFormatting() }).id(plan["id"] as? String ?? "") }
        }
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
        case "USB Manager": usbManager
        case "My Vehicles": vehicleManager
        case "Qualification Center": qualificationCenter
        case "APIM Digital Twin": digitalTwin
        case "Knowledge Base": knowledgeExplorer
        case "Installation": installation
        case "Updates": updates
        case "Backups": backups
        case "Reports": reports
        case "Recovery": recoveryManager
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
        let hasScan = model.imports.contains { $0["profile"] as? String == model.selectedProfile && $0["kind"] as? String == "ford-interrogator" && $0["state"] as? String == "imported" }
        let showVehicleInformation = model.ready == nil && hasScan
        return VStack(alignment: .leading, spacing: 22) {
            heading(hasScan ? "Your vehicle information." : "Your vehicle, ready for the next step.", hasScan ? "Your latest scan is saved on this Mac." : "Scan your radio to check its software and available storage.")
            card(model.profileName, symbol: "car") {
                vehicleSummary
                Button("Select Vehicle") { model.section = "My Vehicles" }
            }
            card(model.ready != nil ? "USB ready" : showVehicleInformation ? "Scan imported" : "Scan your vehicle", symbol: "externaldrive") {
                Text(model.ready != nil ? "Open USB Manager for the vehicle instructions." : showVehicleInformation ? "Your radio information is saved. Review it with your vehicle’s records; another scan is not needed unless requested." : "Connect a spare USB drive. Manager prepares Ford’s radio information utility and imports the results when you return.")
                Button(showVehicleInformation ? "View Vehicle Information" : "Open USB Manager") { if showVehicleInformation { model.section = "My Vehicles"; vehiclePage = "Scan reports" } else { model.section = "USB Manager" } }.buttonStyle(.borderedProminent).tint(.teal)
            }
            if let latest=model.imports.first(where: { $0["profile"] as? String == model.selectedProfile }) { importCard(latest) }
        }
    }
    private var vehicleSummary: some View {
        let summaries = model.state["vehicle_software"] as? [String: [String: Any]] ?? [:]
        let info = summaries[model.selectedProfile] ?? [:]
        return VStack(alignment: .leading, spacing: 8) {
            Text(info["sync_build"] as? String == nil ? "Software information not available yet" : "SYNC \(info["sync_version"] as? String ?? "") · \(info["sync_build"] as? String ?? "")")
            if let maps = info["maps"] as? String { Text("Navigation maps: \(maps)").foregroundStyle(.secondary) }
            if let grace = info["gracenote_version"] as? String { Text("Media information: Gracenote \(grace)").foregroundStyle(.secondary) }
            if !info.isEmpty { Text(model.imports.contains(where: { $0["profile"] as? String == model.selectedProfile && $0["kind"] as? String == "ford-interrogator" }) ? "Software shown above is from the About screen. See the scan report for radio and storage information." : "Reported from the radio’s About screen. Hardware and available storage still need a scan.").font(.caption).foregroundStyle(.secondary) }
        }
    }
    private var usbManager: some View {
        VStack(alignment: .leading, spacing: 22) {
            Picker("USB workflow", selection: $usbPage) { Text("Scan vehicle").tag("Discovery"); Text("Import results").tag("Returned Results") }.pickerStyle(.segmented)
            if usbPage == "Returned Results" { reports; Button("Import Ford Scan File…") { model.importInterrogatorLog() }.disabled(model.selectedProfile.isEmpty || model.busy) }
            else {
                if model.identificationProfile == model.selectedProfile && !model.selectedProfile.isEmpty {
                    Text("Additional radio scan selected. Use a spare USB and keep the first scan unchanged.")
                    Button("Use Standard Vehicle Scan") { model.identificationProfile="" }
                }
                usb
            }
        }
    }
    private var vehicleManager: some View {
        VStack(alignment: .leading, spacing: 22) {
            Picker("Vehicle information", selection: $vehiclePage) { ForEach(["Profiles", "Factory settings", "Scan reports"], id: \.self) { Text($0) } }.pickerStyle(.segmented)
            switch vehiclePage {
            case "Factory settings": vehicleOnboarding; factoryConfigurationCache
            case "Scan reports": reports
            case "Features": card("Vehicle features", symbol: "list.bullet") { Text("No configuration changes are available for this vehicle yet. Imported scan information will help identify compatible features."); Button("Browse Read-Only Reference Data") { model.searchKnowledge(); model.section = "Knowledge Base" } }
            default: vehicles; vehicleSummary
            }
        }
    }
    private var recoveryManager: some View {
        VStack(alignment: .leading, spacing: 22) {
            Picker("Recovery area", selection: $recoveryPage) { ForEach(["History & Storage", "Backups", "Rescue Planning", "Activity"], id: \.self) { Text($0) } }.pickerStyle(.segmented)
            switch recoveryPage {
            case "Backups": backups
            case "Rescue Planning": recoveryPlanning
            case "Activity": activity
            default: storageAndRecovery
            }
        }
    }
    private var usb: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Scan your vehicle.", "Prepare Ford’s radio information utility. No jailbreak is required.")
            Picker("Select vehicle", selection: $model.selectedProfile) { ForEach(model.profiles.indices, id: \.self) { i in Text(model.profiles[i]["model"] as? String ?? "Vehicle").tag(model.profiles[i]["id"] as? String ?? "") } }.frame(maxWidth: 420)
            if model.drives.isEmpty { card("Insert a USB drive", symbol: "externaldrive.badge.plus") { Text("Connected USB drives will appear here.") } }
            ForEach(model.drives.compactMap { $0["device"] as? String }, id: \.self) { device in if let drive=model.drives.first(where: { $0["device"] as? String == device }) { driveCard(drive) } }
            Button(model.drive?["needs_format"] as? Bool == true ? "Erase and Prepare Scan USB…" : "Prepare Scan USB") { model.prepareUSB(kind: "ford-interrogator") }.buttonStyle(.borderedProminent).tint(.teal).controlSize(.large).disabled(model.prepareDisabledReason != nil)
            if let reason=model.prepareDisabledReason { Text(reason).foregroundStyle(.secondary) }
            Text("For SYNC 3.4.20282–3.4.23188. Uses the original Ford scan utility. It creates small radio cache files but does not update software, change settings or remove factory packages. Any USB erasure needs your separate confirmation.").font(.caption).foregroundStyle(.secondary)
            if let ready=model.ready {
                card("USB ready", symbol: "checkmark.circle") { Text(ready["instructions"] as? String ?? "Follow the radio’s instructions, then return USB to this Mac.").textSelection(.enabled) }
            }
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
            Label("\((drive["results"] as? [String] ?? []).count) scan result folder(s)", systemImage: "doc.text").font(.caption).foregroundStyle(.secondary)
            HStack { Label(drive["existing_package"] as? Bool == true ? "Existing package preserved" : "No earlier scan package", systemImage: "shippingbox"); Spacer(); Button(model.selectedDevice == id ? "Selected" : "Use This Drive") { model.selectDrive(drive) }.disabled(drive["eligible"] as? Bool != true) }.font(.caption)
        }
    }
    private var vehicles: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("My Vehicles", "Keep each vehicle’s information separate.")
            ForEach(model.profiles.indices, id: \.self) { i in
                let profile = model.profiles[i]
                card(profile["name"] as? String ?? "Vehicle", symbol: "car") { Text(profile["model"] as? String ?? ""); Button("Select Vehicle") { model.selectedProfile = profile["id"] as? String ?? ""; model.section = "USB Manager" } }
            }
            card("Add a vehicle", symbol: "plus.circle") { TextField("Name", text: $newName); TextField("Model and year", text: $newModel); Button("Save Vehicle") { model.saveProfile(name: newName, model: newModel); newName = ""; newModel = "" }.disabled(newName.isEmpty || newModel.isEmpty) }
        }
    }
    private var vehicleOnboarding: some View {
        card("Official vehicle records", symbol: "doc.text.magnifyingglass") {
            Text("Look up vehicle information or import saved factory settings. These may differ from your current settings.").foregroundStyle(.secondary)
            Picker("Vehicle profile", selection: $model.selectedProfile) {
                ForEach(model.profiles.indices, id: \.self) { index in
                    Text(model.profiles[index]["model"] as? String ?? "Vehicle").tag(model.profiles[index]["id"] as? String ?? "")
                }
            }.frame(maxWidth: 420).disabled(model.busy).onChange(of: model.selectedProfile) { _, _ in onboardingVIN = "" }
            SecureField("17-character VIN", text: $onboardingVIN).textFieldStyle(.roundedBorder).frame(maxWidth: 420).disabled(model.busy)
            Text("The VIN is private and is not saved in this input. An explicit authorization identifies the official destinations before it is sent. It is cleared from this field after authorization.").font(.caption).foregroundStyle(.secondary)
            HStack {
                Button("Look Up Official Records…") { if model.onboardVehicle(vin: onboardingVIN) { onboardingVIN = "" } }.buttonStyle(.borderedProminent).tint(.teal).disabled(model.busy || model.selectedProfile.isEmpty || onboardingVIN.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                Button("View Saved Information") { model.inspectVehicleOnboarding() }.disabled(model.busy || model.selectedProfile.isEmpty)
                if !onboardingVIN.isEmpty { Button("Clear VIN") { onboardingVIN = "" } }
            }
            HStack { Button("Open Official Motorcraft") { model.openOfficialMotorcraft() }; Text("Complete any required sign-in or terms review directly with Ford.").font(.caption).foregroundStyle(.secondary) }
            Text("Ford may require account sign-in for factory settings. A factory record does not show later vehicle modifications.").font(.caption).foregroundStyle(.secondary)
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
                Button("View Details") { model.showAssuranceDetail(model.vehicleOnboardingReport) }
            }
        }.onDisappear { onboardingVIN = "" }
    }
    private var factoryConfigurationCache: some View {
        card("Factory settings", symbol: "externaldrive.badge.timemachine") {
            Text("For \(model.profileName). View saved factory settings or import a settings file. Your saved VIN is used to check that the file belongs to this vehicle.").foregroundStyle(.secondary)
            HStack {
                Button("View Saved Factory Settings") { model.inspectFactoryCache() }.disabled(model.busy || model.selectedProfile.isEmpty)
                Button("Import Settings File…") { model.importFactorySnapshot() }.disabled(model.busy || model.selectedProfile.isEmpty)
            }
            Text("Ford files are checked against your vehicle’s VIN. Other exported settings remain separate reference files; they do not replace verified factory settings.").font(.caption).foregroundStyle(.secondary)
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
            card("Start with target discovery", symbol: "checklist") { Text("Native SyncScan installation needs the actual QNX ABI, graphics libraries, supported launch path and recovery procedure. These are not inferred from a simulator."); Button("Prepare Discovery USB") { model.section = "USB Manager" } }
            ForEach((model.state["catalog"] as? [[String: Any]] ?? []).indices, id: \.self) { i in
                let item = (model.state["catalog"] as? [[String: Any]] ?? [])[i]
                HStack { Label(item["kind"] as? String ?? "Package", systemImage: item["available"] as? Bool == true ? "checkmark.circle" : "lock"); Spacer(); Text(item["available"] as? Bool == true ? "Available" : "Awaiting qualification").font(.caption).foregroundStyle(.secondary) }.padding(.vertical, 5)
            }
        }
    }
    private var updates: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Maintain with confidence.", "Application maintenance never runs vehicle coding, module programming or service routines.")
            card("SyncScan Manager 0.7.1", symbol: "shippingbox") { Text(model.components).foregroundStyle(.secondary); Button("Verify Bundled Components") { model.verifyComponents() }; Button("Repair / Apply Validated Local Build") { model.repairApplication() }; Text("Local builds are signature-checked before replacement. Vehicle application and definition updates remain gated by discovered target compatibility.").font(.caption).foregroundStyle(.secondary) }
            card("Deployment history", symbol: "clock.arrow.circlepath") { if model.preparations.isEmpty { Text("No USB preparations yet").foregroundStyle(.secondary) }; ForEach(model.preparations.indices, id: \.self) { i in let p = model.preparations[i]; HStack { Text("Discovery"); Spacer(); Text(p["state"] as? String ?? "Unknown").foregroundStyle(.secondary); Text(p["created"] as? String ?? "").font(.caption2) } } }
        }
    }
    private var backups: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Backups", "Imported scan files are verified and kept privately on this Mac.")
            card("Compare factory settings", symbol: "square.split.2x1") {
                Text("Compare a Ford factory file with a saved settings file. This does not change your vehicle.")
                Button("Compare Factory Settings…") { model.compareAsBuilt() }
            }
            ForEach(model.imports.indices, id: \.self) { i in importCard(model.imports[i]) }
            if model.imports.isEmpty { Text("Your imported vehicle scans will appear here.").foregroundStyle(.secondary) }
        }
    }
    private var reports: some View {
        VStack(alignment: .leading, spacing: 22) {
            heading("Vehicle scans", "Imported information and any scan problems appear here.")
            if model.reviews.contains(where: { $0["can_assign_saved_scan"] as? Bool == true }) {
                Picker("Select vehicle",selection:$model.selectedProfile) { ForEach(model.profiles.indices,id:\.self) { i in Text(model.profiles[i]["model"] as? String ?? "Vehicle").tag(model.profiles[i]["id"] as? String ?? "") } }
            }
            if model.imports.isEmpty { card("No scans imported yet", symbol: "doc.text") { Text("Return your scan USB with Manager open. Your vehicle information will import automatically.").foregroundStyle(.secondary) } }
            ForEach(model.imports.indices, id: \.self) { i in importCard(model.imports[i]) }
            ForEach(model.reviews.indices, id: \.self) { i in
                let review = model.reviews[i]
                card("Collection needs review", symbol: "exclamationmark.triangle") { Text(review["reason"] as? String ?? "Collection could not be verified"); Text("Your original files are preserved.").font(.caption).foregroundStyle(.secondary)
                    if review["can_assign_saved_scan"] as? Bool == true { Button("Import Saved Scan for Selected Vehicle") { model.importSavedFordScan(review["id"] as? String ?? "") }.disabled(model.busy || model.selectedProfile.isEmpty) }
                    Button("View Failure Report") { if let runtime = model.runtime, let path = review["path"] as? String, let data = try? Data(contentsOf: runtime.home.appendingPathComponent(path)) { model.reportText = prettyJSON(data); model.showingReport = true } }
                }
            }
        }
    }
    private func importCard(_ report: [String: Any]) -> some View {
        card(report["vehicle"] as? String ?? "Discovery report", symbol: "doc.text.magnifyingglass") {
            HStack { Text((report["state"] as? String ?? "Unknown").capitalized).font(.caption.weight(.semibold)); Spacer(); Text(report["created"] as? String ?? "").font(.caption2).foregroundStyle(.secondary) }
            if let quality=report["collection_quality"] as? [String:Any],quality["status"] as? String == "partial" { Text("Available radio information saved. Some details were not reported.") }
            else { Text(report["summary"] as? String ?? "") }
            if let part=report["radio_part_number"] as? String { Text("Reported radio part number: \(part)").font(.callout) }
            if let count=report["reported_packages"] as? Int { Text("\(count) software packages reported").font(.callout).foregroundStyle(.secondary) }
            let storage=report["reported_storage"] as? [[String:Any]] ?? []
            ForEach(storage.indices,id: \.self) { index in
                let partition=storage[index]
                let names=["/":"Operating system","/fs/rwdata":"Settings storage","/fs/images":"System storage","/fs/mp":"Application storage","/fs/Nuance":"Voice files","/fs/Nuance/grace":"Media information","/fs/sd/MAP":"Navigation maps"]
                Text("\(names[partition["mount"] as? String ?? ""] ?? "Radio storage"): \(bytes(partition["available_bytes"])) available of \(bytes(partition["total_bytes"]))").font(.callout)
            }
            if !storage.isEmpty { Text("Rounded figures reported by the radio.").font(.caption).foregroundStyle(.secondary) }
            if let quality=report["collection_quality"] as? [String:Any],(quality["unavailable_fields"] as? [String] ?? []).contains("F113") {
                Button("Collect Missing Radio Information") { model.selectedProfile=report["profile"] as? String ?? "";model.identificationProfile=model.selectedProfile;model.section="USB Manager";usbPage="Discovery" }
            }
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
            heading("Settings", "Choose how Manager imports vehicle information.")
            card("Automatic imports", symbol: "externaldrive.badge.checkmark") {
                Text("USB results import automatically while Manager is open.")
                Toggle("Also import at login or when Manager is closed", isOn: Binding(get: { model.background }, set: { model.setBackground($0) }))
                Text("macOS may ask you to enable the login helper.").font(.caption).foregroundStyle(.secondary)
            }
            card("Application support", symbol: "wrench.and.screwdriver") {
                Button("Check Application Files") { model.verifyComponents() }
                if !model.components.isEmpty { Text(model.components).font(.caption) }
                Button("Open Support Folder") { if let home=model.runtime?.home { NSWorkspace.shared.open(home) } }
            }
        }
    }
}
