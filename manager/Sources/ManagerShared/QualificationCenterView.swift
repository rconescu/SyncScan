import SwiftUI

/// Native evidence presentation. A report is never inferred from opening a mode.
public struct QualificationCenterView: View {
    private let report: [String: Any]
    private let busy: Bool
    @Binding private var memoryMiB: Int
    @Binding private var cpus: Int
    private let inspect: () -> Void
    private let qualify: () -> Void
    private let advanced: () -> Void

    public init(report: [String: Any], busy: Bool, memoryMiB: Binding<Int>, cpus: Binding<Int>,
                inspect: @escaping () -> Void, qualify: @escaping () -> Void, advanced: @escaping () -> Void) {
        self.report = report; self.busy = busy; _memoryMiB = memoryMiB; _cpus = cpus
        self.inspect = inspect; self.qualify = qualify; self.advanced = advanced
    }

    public var body: some View {
        VStack(alignment: .leading, spacing: 22) {
            VStack(alignment: .leading, spacing: 8) {
                Text("Qualification Center").font(.system(size: 31, weight: .semibold))
                Text("Build the production application, verify its offline bundle and review the evidence for each execution environment.").foregroundStyle(.secondary)
            }
            VStack(alignment: .leading, spacing: 16) {
                Label("On-demand ARM reference lab", systemImage: "cpu").font(.headline)
                Text("The supported ARM Linux reference is separate from QNX and a vehicle-specific APIM. Selecting this page does not boot a guest. An explicit run acquires lawful missing dependencies, executes supported stages and restores the baseline before reporting its outcome.").foregroundStyle(.secondary)
                HStack {
                    Picker("Guest memory", selection: $memoryMiB) {
                        Text("256 MiB").tag(256); Text("512 MiB").tag(512); Text("1 GiB").tag(1024)
                    }.frame(maxWidth: 240)
                    Picker("Virtual CPUs", selection: $cpus) { Text("1").tag(1); Text("2").tag(2) }.frame(maxWidth: 180)
                }.disabled(busy)
                HStack {
                    Button("Inspect Qualification", action: inspect)
                    Button("Run ARM Offline Qualification", action: qualify).buttonStyle(.borderedProminent).tint(.teal)
                    if !report.isEmpty { Button("Advanced Qualification Report", action: advanced) }
                }.disabled(busy)
                Text("Progress follows completed work. Missing prerequisites, failed tests and unsupported stages remain visible; a command exit or simulated success cannot qualify physical behavior.").font(.caption).foregroundStyle(.secondary)
            }.qualificationCard()

            VStack(alignment: .leading, spacing: 12) {
                Label("Evidence boundaries", systemImage: "checkmark.shield").font(.headline)
                Text("macOS host · Linux host · ARM Linux guest · application and vehicle simulation · QNX runtime · physical APIM").font(.callout)
                Text("Host tests are not guest execution. ARM Linux is not QNX. Static SYNC analysis is not factory execution. Simulated homebrew contracts are not actual FMods execution. No physical result is assumed from this report.").foregroundStyle(.secondary)
            }.qualificationCard()

            if report.isEmpty {
                Text("No qualification report loaded. Inspect existing evidence or start an explicit supported run.").foregroundStyle(.secondary)
            } else {
                VStack(alignment: .leading, spacing: 12) {
                    Text(report["summary"] as? String ?? "Qualification evidence").font(.headline)
                    if let status = report["status"] as? String { Label(status, systemImage: "doc.text.magnifyingglass").textSelection(.enabled) }
                    if let scopes = report["scopes"] { DisclosureGroup("Environment coverage") { evidenceText(scopes) } }
                    if let limitations = report["blockers"] ?? report["limitations"] { DisclosureGroup("Blockers and limitations") { evidenceText(limitations) } }
                }.qualificationCard()
                ForEach(Array(stages.enumerated()), id: \.offset) { index, stage in
                    stageCard(stage, index: index)
                }
                if stages.isEmpty { Text("No individual stage results were returned. The application does not infer passed stages.").font(.callout).foregroundStyle(.secondary) }
                if let resources = report["resources"] { DisclosureGroup("Measured resource use") { evidenceText(resources) } }
                if let evidence = report["evidence"] { DisclosureGroup("Execution evidence") { evidenceText(evidence) } }
                CommunityRuntimeView()
            }
        }
    }

    private var stages: [[String: Any]] { Array((report["stages"] as? [[String: Any]] ?? []).prefix(100)) }
    private func stageCard(_ stage: [String: Any], index: Int) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .firstTextBaseline) {
                Text(stage["title"] as? String ?? stage["stage"] as? String ?? stage["name"] as? String ?? "Stage \(index + 1)").font(.headline)
                Spacer()
                Text(stage["status"] as? String ?? "No recorded result").font(.caption.weight(.semibold)).textSelection(.enabled)
            }
            if let kind = stage["kind"] as? String ?? stage["scope"] as? String { Text(kind).font(.caption).foregroundStyle(.secondary) }
            if let blocker = stage["blocker"] ?? stage["limitations"] { evidenceText(blocker).foregroundStyle(.secondary) }
            if let evidence = stage["evidence"] { DisclosureGroup("Stage evidence") { evidenceText(evidence) } }
        }.qualificationCard()
    }
    private func evidenceText(_ value: Any) -> some View {
        Text(labJSON(value)).font(.system(.caption, design: .monospaced)).textSelection(.enabled)
            .frame(maxWidth: .infinity, alignment: .leading).padding(.top, 6)
    }
}

private extension View {
    func qualificationCard() -> some View {
        padding(22).frame(maxWidth: .infinity, alignment: .leading).background(.background, in: RoundedRectangle(cornerRadius: 15))
            .overlay(RoundedRectangle(cornerRadius: 15).stroke(.quaternary))
    }
}
