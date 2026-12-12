import SwiftUI
import WebKit

/// One panel's web view, kept alive so switching tabs does not sign you out or reload.
final class WebModel: NSObject, ObservableObject {
    let panel: Panel
    let webView: WKWebView
    @Published var progress: Double = 0
    @Published var loading = false
    @Published var failed = false
    private var observers: [NSKeyValueObservation] = []
    private var downloadFile: URL?
    private var userSent = false
    private var passSent = false

    init(panel: Panel) {
        self.panel = panel
        let configuration = WKWebViewConfiguration()
        configuration.allowsInlineMediaPlayback = true
        let controller = WKUserContentController()
        configuration.userContentController = controller
        webView = WKWebView(frame: .zero, configuration: configuration)
        super.init()
        controller.add(ScriptBridge(self), name: "tgc")
        NotificationCenter.default.addObserver(forName: .tgcReload, object: nil, queue: .main) { [weak self] note in
            guard let self = self, (note.object as? String) == self.panel.id else { return }
            self.userSent = false
            self.passSent = false
            self.load()
        }
        webView.navigationDelegate = self
        webView.allowsBackForwardNavigationGestures = true
        observers.append(webView.observe(\.estimatedProgress, options: [.new]) { [weak self] view, _ in
            let value = view.estimatedProgress
            DispatchQueue.main.async { self?.progress = value }
        })
        observers.append(webView.observe(\.isLoading, options: [.new]) { [weak self] view, _ in
            let value = view.isLoading
            DispatchQueue.main.async { self?.loading = value }
        })
        load()
    }

    func load() {
        failed = false
        webView.load(URLRequest(url: panel.url))
    }

    /// Fills the saved login, but only on this panel's own pages.
    func inject() {
        guard Logins.auto(panel.id), let url = webView.url,
              url.absoluteString.hasPrefix(panel.url.absoluteString + "/") else { return }
        let path = panel.id == "games" ? "/auth/login" : "/login"
        let options = "({path:\(Script.quote(path))"
            + ",name:\(Script.quote(Logins.name(panel.id)))"
            + ",secret:\(Script.quote(Logins.secret(panel.id)))"
            + ",user:\(userSent ? "false" : "true")"
            + ",pass:\(passSent ? "false" : "true")})"
        webView.evaluateJavaScript(Script.login + options, completionHandler: nil)
    }

    /// Messages from the login script: "sent\nstep", "user\nname" or "save\nname\npassword".
    func remember(_ message: String) {
        let parts = message.split(separator: "\n", maxSplits: 2, omittingEmptySubsequences: false).map(String.init)
        guard parts.count >= 2 else { return }
        if parts[0] == "sent" {
            if parts[1] == "user" { userSent = true } else { passSent = true }
            return
        }
        if !parts[1].isEmpty { Vault.save(parts[1], key: "user." + panel.id) }
        if parts[0] == "save" && parts.count == 3 { Vault.save(parts[2], key: "pass." + panel.id) }
    }
}

/// Holds the model weakly, because a web view keeps its message handlers alive.
final class ScriptBridge: NSObject, WKScriptMessageHandler {
    weak var model: WebModel?
    init(_ model: WebModel) { self.model = model }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        if let text = message.body as? String { model?.remember(text) }
    }
}

extension WebModel: WKNavigationDelegate, WKDownloadDelegate {
    func webView(_ webView: WKWebView, decidePolicyFor navigationAction: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = navigationAction.request.url else { decisionHandler(.allow); return }
        if navigationAction.shouldPerformDownload { decisionHandler(.download); return }
        let scheme = url.scheme ?? ""
        let host = url.host ?? ""
        let isWeb = scheme == "http" || scheme == "https"
        let ours = host == "thegamingcrib.net" || host.hasSuffix(".thegamingcrib.net")
        if navigationAction.navigationType == .linkActivated && (!isWeb || !ours) {
            UIApplication.shared.open(url)
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, decidePolicyFor navigationResponse: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        if let http = navigationResponse.response as? HTTPURLResponse,
           let disposition = http.value(forHTTPHeaderField: "Content-Disposition"),
           disposition.lowercased().contains("attachment") {
            decisionHandler(.download)
            return
        }
        decisionHandler(navigationResponse.canShowMIMEType ? .allow : .download)
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse,
                  suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        let folder = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let file = folder.appendingPathComponent(suggestedFilename)
        downloadFile = file
        completionHandler(file)
    }

    /// iOS apps have no shared Downloads folder, so the file goes to the share sheet (Save to Files, AirDrop and so on).
    func downloadDidFinish(_ download: WKDownload) {
        guard let file = downloadFile else { return }
        DispatchQueue.main.async { SharePresenter.present(file) }
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        DispatchQueue.main.async { self.failed = false }
        inject()
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        if (error as NSError).code == NSURLErrorCancelled { return }
        DispatchQueue.main.async { self.failed = true }
    }
}

enum SharePresenter {
    static func present(_ file: URL) {
        let scene = UIApplication.shared.connectedScenes
            .compactMap { $0 as? UIWindowScene }
            .first { $0.activationState == .foregroundActive }
        guard var top = scene?.windows.first(where: { $0.isKeyWindow })?.rootViewController else { return }
        while let next = top.presentedViewController { top = next }
        let sheet = UIActivityViewController(activityItems: [file], applicationActivities: nil)
        sheet.popoverPresentationController?.sourceView = top.view
        sheet.popoverPresentationController?.sourceRect = CGRect(x: top.view.bounds.midX, y: top.view.bounds.midY, width: 0, height: 0)
        top.present(sheet, animated: true)
    }
}

struct WebContainer: UIViewRepresentable {
    let model: WebModel

    func makeUIView(context: Context) -> WKWebView { model.webView }
    func updateUIView(_ uiView: WKWebView, context: Context) {}
}

struct PanelView: View {
    @ObservedObject var model: WebModel

    var body: some View {
        ZStack(alignment: .top) {
            WebContainer(model: model)
            if model.loading {
                ProgressView(value: model.progress)
                    .progressViewStyle(.linear)
            }
            if model.failed {
                VStack(spacing: 12) {
                    Text("Can't reach \(model.panel.title)").font(.headline)
                    Text("Check your connection and try again.").foregroundColor(.secondary)
                    Button("Try again") { model.load() }
                        .buttonStyle(.borderedProminent)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Color(UIColor.systemBackground))
            }
        }
    }
}
