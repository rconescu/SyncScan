import SwiftUI

/// The zero-cost homebrew route has no registration, sales or purchase workflow.
public struct CommunityRuntimeView: View {
    public init() {}
    public var body: some View {
        DisclosureGroup("Community runtime status") {
            VStack(alignment: .leading, spacing: 12) {
                Text("The free Apple Silicon compiler is available. Genuine QNX execution is not yet available.").font(.callout)
                Text("The community environment includes separately licensed QNX files. Public availability does not establish permission to use them. SyncScan does not download that SDK or ask you to register, contact a vendor or purchase tools.").font(.callout)
                Text("Application simulation and the ARM Linux lab remain available. Neither runs factory SYNC screens. A matching, lawfully usable runtime and startup environment are still needed for QNX execution.").font(.caption).foregroundStyle(.secondary)
            }.padding(.top, 10)
        }
    }
}
