import Foundation

/// QMP commands on a private UNIX socket, bounded responses and exact reply IDs.
public final class GuestControl {
    private let channel:UnixChannel
    private let lock=NSLock()
    private var events:[[String:Any]]=[]
    public init(path:String)throws {
        channel=try UnixChannel(path:path)
        guard let greeting=try JSONSerialization.jsonObject(with:channel.line()) as? [String:Any],greeting["QMP"] != nil else{throw GuestChannelError.protocolError}
        _ = try command("qmp_capabilities")
    }
    public func waitForRemoval(_ device:String)throws {
        lock.lock();defer{lock.unlock()}
        func matches(_ r:[String:Any])->Bool {r["event"] as? String=="DEVICE_DELETED" && (r["data"] as? [String:Any])?["device"] as? String==device}
        if let index=events.firstIndex(where:matches){events.remove(at:index);return}
        for _ in 0..<128 {
            guard let row=try JSONSerialization.jsonObject(with:channel.line()) as? [String:Any],row["event"] != nil else{throw GuestChannelError.protocolError}
            if matches(row){return}
        };throw GuestChannelError.invalid
    }
    public func close(){channel.close()}
    public func command(_ name:String,arguments:[String:Any]=[:])throws->[String:Any] {
        let readCPU = name=="human-monitor-command" && arguments.count==1 && arguments["command-line"] as? String=="info registers"
        guard readCPU || ["qmp_capabilities","query-status","system_powerdown","system_reset","quit","device_add","device_del","blockdev-add","blockdev-del","query-mice","query-block"].contains(name) else{throw GuestChannelError.invalid}
        lock.lock();defer{lock.unlock()};let id=UUID().uuidString
        var data=try JSONSerialization.data(withJSONObject:["execute":name,"arguments":arguments,"id":id]);data.append(10);try channel.write(data)
        for _ in 0..<128 {
            guard let row=try JSONSerialization.jsonObject(with:channel.line()) as? [String:Any] else{throw GuestChannelError.protocolError}
            if row["event"] != nil {guard events.count<128 else{throw GuestChannelError.invalid};events.append(row);continue}
            guard row["id"] as? String==id else{throw GuestChannelError.protocolError}
            if let error=row["error"] as? [String:Any] { throw GuestChannelError.commandRejected(String((error["desc"] as? String ?? "Guest command failed").prefix(256))) }
            return row
        };throw GuestChannelError.invalid
    }
}
