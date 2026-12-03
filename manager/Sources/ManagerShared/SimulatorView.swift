import SwiftUI
import WebKit

public struct SimulatorView: NSViewRepresentable {
    public let url: URL
    public init(url: URL) { self.url = url }
    public func makeNSView(context: Context) -> WKWebView {
        let view = WKWebView(); view.load(URLRequest(url: url)); return view
    }
    public func updateNSView(_ view: WKWebView, context: Context) {
        if view.url == nil { view.load(URLRequest(url: url)) }
    }
}
