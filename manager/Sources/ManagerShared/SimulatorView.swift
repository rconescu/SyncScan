import SwiftUI
import WebKit
import AppKit

public struct SimulatorView: NSViewRepresentable {
    public let url: URL
    public init(url: URL) { self.url = url }
    public func makeCoordinator() -> SimulatorCoordinator { SimulatorCoordinator(origin: url) }
    public func makeNSView(context: Context) -> WKWebView {
        let view = WKWebView()
        view.uiDelegate = context.coordinator
        view.navigationDelegate = context.coordinator
        view.load(URLRequest(url: url))
        return view
    }
    public func updateNSView(_ view: WKWebView, context: Context) {
        context.coordinator.origin = url
        if view.url?.host != url.host || view.url?.port != url.port { view.load(URLRequest(url: url)) }
    }
}

@MainActor public final class SimulatorCoordinator: NSObject, WKUIDelegate, WKNavigationDelegate {
    var origin: URL
    init(origin: URL) { self.origin = origin }
    public static func trusted(_ candidate: URL?, origin: URL) -> Bool {
        guard let candidate else { return false }
        return origin.scheme == "http" && origin.host == "127.0.0.1" && origin.port != nil &&
            candidate.scheme == "http" && candidate.host == "127.0.0.1" && candidate.port == origin.port &&
            candidate.user == nil && candidate.password == nil
    }
    public func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        decisionHandler(Self.trusted(navigationAction.request.url, origin: origin) ? .allow : .cancel)
    }
    public func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        guard Self.trusted(frame.request.url, origin: origin) else { completionHandler(false); return }
        let alert = NSAlert()
        alert.messageText = "Confirm simulated change"
        alert.informativeText = String(message.prefix(2048)) + "\n\nThis changes only the application simulator. No vehicle is connected."
        alert.addButton(withTitle: "Apply Simulated Change")
        alert.addButton(withTitle: "Cancel")
        completionHandler(alert.runModal() == .alertFirstButtonReturn)
    }
}
