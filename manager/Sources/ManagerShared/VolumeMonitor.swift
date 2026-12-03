import Foundation
import DiskArbitration

public final class VolumeMonitor {
    private var session: DASession?
    private var pending: DispatchWorkItem?
    private let changed: () -> Void
    private let observed: ((String) -> Void)?
    public init(includeAllMedia: Bool = false, observed: ((String) -> Void)? = nil, changed: @escaping () -> Void) {
        self.changed = changed
        self.observed = observed
        session = DASessionCreate(kCFAllocatorDefault)
        if let session {
            let context = Unmanaged.passUnretained(self).toOpaque()
            let match: CFDictionary? = includeAllMedia ? nil : [kDADiskDescriptionDeviceProtocolKey as String: "USB"] as CFDictionary
            DARegisterDiskAppearedCallback(session, match, { disk, context in
                guard let context else { return }
                Unmanaged<VolumeMonitor>.fromOpaque(context).takeUnretainedValue().notify(disk, kind: "appeared")
            }, context)
            DARegisterDiskDisappearedCallback(session, match, { disk, context in
                guard let context else { return }
                Unmanaged<VolumeMonitor>.fromOpaque(context).takeUnretainedValue().notify(disk, kind: "disappeared")
            }, context)
            let keys = [kDADiskDescriptionVolumePathKey, kDADiskDescriptionVolumeUUIDKey, kDADiskDescriptionMediaSizeKey] as CFArray
            DARegisterDiskDescriptionChangedCallback(session, match, keys, { disk, _, context in
                guard let context else { return }
                Unmanaged<VolumeMonitor>.fromOpaque(context).takeUnretainedValue().notify(disk, kind: "changed")
            }, context)
            DASessionSetDispatchQueue(session, .main)
        }
    }
    private func notify(_ disk: DADisk, kind: String) {
        let info = DADiskCopyDescription(disk) as? [String: Any] ?? [:]
        observed?(kind + ":" + (info[kDADiskDescriptionVolumeNameKey as String] as? String ?? ""))
        pending?.cancel()
        let work = DispatchWorkItem { [weak self] in self?.changed() }
        pending = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.35, execute: work)
    }
    deinit { if let session { DASessionSetDispatchQueue(session, nil) }; pending?.cancel() }
}
