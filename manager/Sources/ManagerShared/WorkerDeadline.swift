import Foundation
import Darwin

/// A one-shot deadline for an owned JSON worker, never continuous polling.
public final class WorkerDeadline: @unchecked Sendable {
    private let lock=NSLock()
    private var expired=false
    private var timer:DispatchWorkItem?
    public var didExpire:Bool { lock.lock();defer {lock.unlock()};return expired }
    public init(process:Process,seconds:TimeInterval) {
        let item=DispatchWorkItem { [weak self,weak process] in
            guard let self,let process,process.isRunning else { return }
            self.lock.lock();self.expired=true;self.lock.unlock()
            process.terminate()
            DispatchQueue.global().asyncAfter(deadline:.now()+2) { [weak process] in
                if let process,process.isRunning { Darwin.kill(process.processIdentifier,SIGKILL) }
            }
        }
        timer=item;DispatchQueue.global().asyncAfter(deadline:.now()+seconds,execute:item)
    }
    public func cancel() { timer?.cancel();timer=nil }
    deinit { timer?.cancel() }
}
