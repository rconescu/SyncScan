// swift-tools-version: 5.9
import PackageDescription
let package = Package(
    name: "SyncScanManager",
    platforms: [.macOS(.v14)],
    products: [.executable(name: "SyncScanManager", targets: ["SyncScanManager"]),
               .executable(name: "SyncScanAgent", targets: ["SyncScanAgent"]),
               .executable(name: "SyncScanSimulator", targets: ["SyncScanSimulator"])],
    targets: [
        .target(name: "ManagerShared", linkerSettings: [.linkedFramework("DiskArbitration"), .linkedFramework("AppKit"), .linkedFramework("SwiftUI"), .linkedFramework("WebKit")]),
        .executableTarget(name: "SyncScanManager", dependencies: ["ManagerShared"], linkerSettings: [.linkedFramework("SwiftUI"), .linkedFramework("WebKit"), .linkedFramework("ServiceManagement")]),
        .executableTarget(name: "SyncScanDiskInventory", linkerSettings: [.linkedFramework("DiskArbitration"), .linkedFramework("IOKit")]),
        .executableTarget(name: "SyncScanAgent", dependencies: ["ManagerShared"]),
        .executableTarget(name: "RadioBridgeProbe", dependencies: ["RadioEmulation"]),
        .target(name: "RadioEmulation", linkerSettings: [.linkedFramework("AppKit")]),
        .executableTarget(name: "SyncScanSimulator", dependencies: ["RadioEmulation"]),
        .executableTarget(name: "SyncScanEngineeringHarness", dependencies: ["ManagerShared"]),
        .testTarget(name: "RadioEmulationTests", dependencies: ["RadioEmulation"]),
        .testTarget(name: "ManagerSharedTests", dependencies: ["ManagerShared"]),
        .testTarget(name: "ManagerModelTests", dependencies: ["SyncScanManager"])
    ]
)
