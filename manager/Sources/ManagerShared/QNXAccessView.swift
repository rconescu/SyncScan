import SwiftUI
import AppKit

public struct QNXAccessView: View {
    public init() {}
    public var body: some View {
        DisclosureGroup("Get QNX Access") {
            VStack(alignment: .leading, spacing: 12) {
                Text("Start with a myQNX account. Registration alone does not grant a legacy SDK, BSP or Ford runtime license.").font(.callout)
                Link("Create or sign in to myQNX", destination: URL(string: "https://www.qnx.com/account/login.html")!)
                Text("For this Ford reference, request ARM32 QNX 6.5 development access and confirmation of the applicable service pack. The compiler is built and an experimental executable links; normal application startup and graphics still need matching licensed components. QNX 6.6 and 8 are separate environments, not interchangeable replacements.").font(.callout)
                HStack {
                    Link("Legacy product downloads", destination: URL(string: "https://www.qnx.com/download/group.html?programid=64559")!)
                    Link("OMAP5432 BSP information", destination: URL(string: "https://community.qnx.com/sf/wiki/do/viewPage/projects.bsp/wiki/TexasInstrumentsOMAP5432EVM")!)
                }
                Text("SyncScan will manage compatible tools in an isolated development environment. You do not need to install an old SDK into macOS or configure a VM yourself. Account creation, verification and license acceptance remain your actions. No message is sent by this panel.").font(.caption).foregroundStyle(.secondary)
                DisclosureGroup("Optional newer learning environment") {
                    Text("QNX Everywhere offers a separate non-commercial SDP 8.0 learning path. It does not grant legacy ARM32 access or establish compatibility with the Ford software.").font(.callout)
                    Link("QNX Everywhere", destination: URL(string: "https://www.qnx.com/getqnx")!)
                }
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

    The reference software contains ARM32 little-endian EABI5 objects requesting /usr/lib/ldqnx.so.2 and libc.so.3, plus a kernel containing a 6.5.0 version marker. TI documents OMAP5 for SYNC 3; my specific APIM chipset is still unknown. A native Apple Silicon GNU/QNX compiler is already source-built, and a private static-link experiment succeeds against retained runtime exports without executing them.

    Please separate the permissions/components needed for (1) compiling/linking my own C application and executing it on my existing authorized radio, (2) booting a standalone QNX reference VM, and (3) running acquired Ford applications off-device, which may also need Ford permission. I will not assume these grants are equivalent.

    For (1), can I obtain ARM-capable SDP 6.5.0 headers, crt1/crti/crtn and appropriate compiler support/startup files, libc/libm and Screen/EGL development interfaces? Please confirm required SP1/Cortex-A15 kernel/libc patches and the supported ARMv7 softfp variant. If 6.6 is offered instead, please identify the ABI/runtime migration requirements rather than treating it as a drop-in 6.5 SDK. I use C for the native frontend; C++ library ABI rights are separate if needed later.

    For (2), please confirm availability and permitted personal/evaluation use of a QNX 6.5 Cortex-A15 QEMU virt BSP/reference image (including startup/libstartup, timer support and serial driver), or an appropriate authorized OMAP5430/5432 reference BSP with Screen. I can provision an isolated supported x86 Linux host on my Apple Silicon Mac. I understand that a generic reference VM does not emulate an APIM and that legacy products are end of life.

    Please confirm any no-cost personal/evaluation path and runtime/graphics limits. No paid purchase is authorized. QNX 8 learning access alone would not grant these legacy rights. I will not redistribute proprietary components, bypass security controls or modify a vehicle during this work.
    """
}
