import SwiftUI

/// Shared native confirmation. No acknowledgement survives a new presentation.
public struct DiskFormatConfirmation: View {
    public let disk: [String: Any]
    public let previewOnly: Bool
    public let filesystem: String
    public let cancel: () -> Void
    public let confirm: () -> Void
    @State private var acknowledged = false
    public init(disk: [String: Any], previewOnly: Bool = false, filesystem: String = "FAT32", cancel: @escaping () -> Void, confirm: @escaping () -> Void) {
        self.disk=disk; self.previewOnly=previewOnly; self.filesystem=filesystem; self.cancel=cancel; self.confirm=confirm
    }
    public var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Label("Erase this USB drive?", systemImage: "exclamationmark.triangle.fill").font(.title2.bold()).foregroundStyle(.orange)
            Text("All existing data on this entire disk will be permanently erased.").font(.headline)
            Grid(alignment: .leading, horizontalSpacing: 22, verticalSpacing: 9) {
                row("Device", disk["media_name"] as? String ?? "Unknown")
                row("Manufacturer", reported("manufacturer"))
                row("Model", disk["model"] as? String ?? disk["media_name"] as? String ?? "Not reported")
                row("Capacity", ByteCountFormatter.string(fromByteCount: (disk["capacity"] as? NSNumber)?.int64Value ?? 0, countStyle: .file))
                row("Physical disk", disk["device"] as? String ?? "Unknown")
                row("Connection", disk["protocol"] as? String ?? "Unknown")
                row("Current partition scheme", disk["scheme"] as? String ?? "Unknown")
                row("Volumes / filesystems", volumes)
                row("New layout", "Master Boot Record (MBR) · \(filesystem) · SYNCSCAN")
            }.font(.callout).textSelection(.enabled)
            if previewOnly { Text("Review only. This compatible drive does not need formatting; erasure is disabled in this review.").foregroundStyle(.secondary) }
            Toggle("I have checked these details and this is the intended disk to erase.", isOn: $acknowledged)
            Text("Authorization applies only to this device identity and preparation session. Removing or changing the disk cancels it.").font(.caption).foregroundStyle(.secondary)
            HStack { Button("Cancel", action: cancel).keyboardShortcut(.cancelAction); Spacer(); Button("Erase and Prepare USB", role: .destructive, action: confirm).disabled(!acknowledged || previewOnly) }
        }.padding(28).frame(width: 610)
    }
    private func reported(_ key:String) -> String { let value=(disk[key] as? String ?? "").trimmingCharacters(in:.whitespacesAndNewlines);return value.isEmpty ? "Not reported" : value }
    private var volumes: String {
        let rows=disk["volumes"] as? [[String:Any]] ?? []
        return rows.isEmpty ? "No mounted filesystem" : rows.map { "\($0["device"] as? String ?? "") · \($0["name"] as? String ?? "Unnamed") · \($0["filesystem_label"] as? String ?? $0["filesystem"] as? String ?? "Unknown")" }.joined(separator: "\n")
    }
    private func row(_ title: String, _ value: String) -> some View { GridRow { Text(title).foregroundStyle(.secondary); Text(value) } }
}
