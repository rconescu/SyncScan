import AppKit
import Foundation

/// macOS file-service authorization for one selected volume, separate from
/// destructive disk authorization. No Full Disk Access or global policy change.
@MainActor public final class RemovableAccess {
    private var grants:[String:URL]=[:]
    public init() {}
    public func authorize(disk:[String:Any],fingerprint:String) throws {
        let volumes=(disk["volumes"] as? [[String:Any]] ?? []).filter { ($0["fat32"] as? Bool == true || ($0["filesystem"] as? String)?.lowercased() == "exfat") && $0["mount"] as? String != nil }
        guard volumes.count==1,let path=volumes[0]["mount"] as? String else { throw ManagerError.message("The selected USB volume must be mounted before access can be authorized.") }
        let root=URL(fileURLWithPath:path,isDirectory:true).resolvingSymlinksInPath()
        let key=fingerprint+":"+(volumes[0]["uuid"] as? String ?? "unknown")
        if grants[key]?.resolvingSymlinksInPath().path==root.path { return }
        let panel=NSOpenPanel()
        panel.title="Allow access to the selected USB"
        panel.message="Allow SyncScan Manager to create and verify its package on \(volumes[0]["name"] as? String ?? "this USB") (\(disk["device"] as? String ?? "")). This grants file access only. It does not authorize formatting or erasure. The selected USB folder is already open."
        panel.prompt="Allow USB Access"
        panel.directoryURL=root
        panel.canChooseFiles=false;panel.canChooseDirectories=true
        panel.allowsMultipleSelection=false;panel.canCreateDirectories=false
        guard panel.runModal() == .OK,let chosen=panel.url,chosen.resolvingSymlinksInPath().path==root.path else { throw ManagerError.message("USB file access was cancelled or a different folder was selected. No readiness is claimed.") }
        let expected=volumes[0]["uuid"] as? String
        let actual=try root.resourceValues(forKeys:[.volumeUUIDStringKey]).volumeUUIDString
        if let expected, let actual, expected.caseInsensitiveCompare(actual) != .orderedSame { throw ManagerError.message("The volume changed during access authorization. Select it again.") }
        _ = chosen.startAccessingSecurityScopedResource()
        grants[key]=chosen
    }
}
