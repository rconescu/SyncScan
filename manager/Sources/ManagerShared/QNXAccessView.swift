import SwiftUI
import AppKit

public struct QNXAccessView: View {
    public init() {}
    public var body: some View {
        DisclosureGroup("Get QNX Access") {
            VStack(alignment: .leading, spacing: 12) {
                Text("Start with a myQNX account. Registration alone does not grant a legacy SDK, BSP or Ford runtime license.").font(.callout)
                Link("Create or sign in to myQNX", destination: URL(string: "https://www.qnx.com/account/login.html")!)
                Text("For a newer independent lab, request the free non-commercial QNX SDP 8.0 license through QNX Everywhere. Review the terms and deploy the entitlement in your account. This can support native-core testing; it does not establish compatibility with the older Ford software.").font(.callout)
                Link("Request QNX Everywhere access", destination: URL(string: "https://www.qnx.com/getqnx")!)
                Text("For this Ford reference, ask QNX about the full ARM-capable SDP 6.5.0 plus Service Pack 1, or SDP 6.6, and the TI OMAP5432 EVM BSP. These legacy products are end of life; availability and permitted use need vendor confirmation. An x86-only kit is insufficient. SDK, runtime, graphics and BSP rights may be separate.").font(.callout)
                HStack {
                    Link("Legacy product downloads", destination: URL(string: "https://www.qnx.com/download/group.html?programid=64559")!)
                    Link("OMAP5432 BSP information", destination: URL(string: "https://community.qnx.com/sf/wiki/do/viewPage/projects.bsp/wiki/TexasInstrumentsOMAP5432EVM")!)
                }
                Text("SyncScan will manage compatible tools in an isolated development environment. You do not need to install an old SDK into macOS or configure a VM yourself. Account creation, verification and license acceptance remain your actions. No message is sent by this panel.").font(.caption).foregroundStyle(.secondary)
                DisclosureGroup("Suggested access request") {
                    Text(QNXAccessRequest.text).textSelection(.enabled).font(.callout)
                    Button("Copy Access Request") {
                        NSPasteboard.general.clearContents()
                        NSPasteboard.general.setString(QNXAccessRequest.text, forType: .string)
                    }
                }
            }.padding(.top, 10)
        }
    }
}

public enum QNXAccessRequest {
    public static let text = """
    I am developing a personal, non-commercial native C application and an isolated reference lab for Ford SYNC 3 compatibility research. I use an Apple Silicon Mac and can provision an isolated x86 Linux development host.

    Please advise whether I can obtain the full ARM-capable QNX SDP 6.5.0 plus SP1, or SDP 6.6, and the TI OMAP5432 EVM BSP, including any required Cortex-A15 kernel/libc patch. Please confirm supported host requirements, compiler variants, runtime/graphics development rights, evaluation or non-commercial eligibility, and permission for virtual reference execution. I understand that legacy products are end of life and that free account registration does not itself grant those entitlements.

    I can start with QNX Everywhere/SDP 8.0 for independent native-core testing, but that does not establish the older Ford ABI or grant off-device Ford software execution rights. I will not redistribute proprietary firmware or QNX components, bypass security controls, or modify a physical vehicle during this work.
    """
}
