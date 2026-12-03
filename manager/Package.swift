// swift-tools-version: 5.9
import PackageDescription
let package = Package(
    name: "SyncScanManager",
    platforms: [.macOS(.v14)],
    products: [.executable(name: "SyncScanManager", targets: ["SyncScanManager"]),
               .executable(name: "SyncScanAgent", targets: ["SyncScanAgent"])],
    targets: [
        .target(name: "ManagerShared", linkerSettings: [.linkedFramework("DiskArbitration"), .linkedFramework("AppKit")]),
        .executableTarget(name: "SyncScanManager", dependencies: ["ManagerShared"], linkerSettings: [.linkedFramework("SwiftUI"), .linkedFramework("WebKit"), .linkedFramework("ServiceManagement")]),
        .executableTarget(name: "SyncScanAgent", dependencies: ["ManagerShared"]),
        .testTarget(name: "ManagerSharedTests", dependencies: ["ManagerShared"])
    ]
)
