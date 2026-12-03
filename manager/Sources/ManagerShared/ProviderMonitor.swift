import Foundation
import Darwin

/// Native notifications for inert downloads in the private provider inbox.
/// Directory events discover nested downloads; file events detect completion writes.
/// The short timer debounces actual events, never polls for files or reads packages.
@MainActor public final class ProviderMonitor {
    public let directory: URL
    private var sources: [String: DispatchSourceFileSystemObject] = [:]
    private var identities: [String: (device: dev_t, inode: ino_t)] = [:]
    private var pending: DispatchWorkItem?
    private var stopped = false
    private let debounce: TimeInterval
    private let changed: @MainActor () -> Void
    private let maximumWatches = 256
    private let maximumEntries = 1024

    public init(directory: URL, debounce: TimeInterval = 0.6, changed: @escaping @MainActor () -> Void) throws {
        let requested = directory.standardizedFileURL
        if let attributes = try? FileManager.default.attributesOfItem(atPath: requested.path), attributes[.type] as? FileAttributeType != .typeDirectory {
            throw ManagerError.message("The provider inbox must be a real directory, not a linked or special file.")
        }
        try FileManager.default.createDirectory(at: requested, withIntermediateDirectories: true)
        self.directory = requested.resolvingSymlinksInPath()
        self.debounce = max(0.05, min(debounce, 5))
        self.changed = changed
        refreshWatches()
        guard sources[self.directory.path] != nil else {
            throw ManagerError.message("macOS could not establish provider download notifications.")
        }
    }

    private func refreshWatches() {
        guard !stopped else { return }
        var paths: Set<String> = [directory.path]
        let keys: [URLResourceKey] = [.isDirectoryKey, .isRegularFileKey, .isSymbolicLinkKey]
        if let enumerator = FileManager.default.enumerator(at: directory, includingPropertiesForKeys: keys, options: []) {
            var inspected = 0
            for case let entry as URL in enumerator {
                inspected += 1
                if inspected > maximumEntries || paths.count >= maximumWatches { break }
                let depth = entry.pathComponents.count - directory.pathComponents.count
                guard let values = try? entry.resourceValues(forKeys: Set(keys)), values.isSymbolicLink != true, depth <= 8 else {
                    enumerator.skipDescendants(); continue
                }
                if values.isDirectory == true || values.isRegularFile == true { paths.insert(entry.path) }
            }
        }
        for path in Array(sources.keys) where !paths.contains(path) { sources.removeValue(forKey: path)?.cancel(); identities.removeValue(forKey: path) }
        for path in paths {
            var current = stat()
            if let identity = identities[path], sources[path] != nil, lstat(path, &current) == 0, identity.device == current.st_dev, identity.inode == current.st_ino { continue }
            sources.removeValue(forKey: path)?.cancel(); identities.removeValue(forKey: path)
            let descriptor = Darwin.open(path, O_EVTONLY | O_NOFOLLOW | O_CLOEXEC)
            guard descriptor >= 0 else { continue }
            var metadata = stat()
            guard fstat(descriptor, &metadata) == 0, (metadata.st_mode & S_IFMT == S_IFDIR || metadata.st_mode & S_IFMT == S_IFREG) else {
                Darwin.close(descriptor); continue
            }
            let source = DispatchSource.makeFileSystemObjectSource(fileDescriptor: descriptor, eventMask: [.write, .extend, .attrib, .link, .rename, .delete, .revoke], queue: .main)
            source.setEventHandler { [weak self] in MainActor.assumeIsolated { self?.directoryChanged() } }
            source.setCancelHandler { Darwin.close(descriptor) }
            sources[path] = source
            identities[path] = (metadata.st_dev, metadata.st_ino)
            source.resume()
        }
    }

    // Internal for deterministic debounce/stop tests; native events use this path.
    func directoryChanged() {
        guard !stopped else { return }
        pending?.cancel()
        let work = DispatchWorkItem { [weak self] in
            guard let self, !self.stopped else { return }
            self.refreshWatches()
            self.changed()
        }
        pending = work
        DispatchQueue.main.asyncAfter(deadline: .now() + debounce, execute: work)
    }

    public func stop() {
        stopped = true; pending?.cancel(); pending = nil
        for source in sources.values { source.cancel() }
        sources.removeAll()
        identities.removeAll()
    }

    deinit {
        pending?.cancel()
        for source in sources.values { source.cancel() }
    }
}
