import AppKit
import Foundation
import WebKit

// The Layerling app: one window with the local Layerling editor in it (no browser).
// Settings come from Info.plist: LayerlingURL (default http://127.0.0.1:3000/) and LayerlingServerLabel
// (the launchd job that runs the server, default com.layerling.local-server).
// The chat launcher starts a separate app instance for each dedicated editor.
private let info = Bundle.main.infoDictionary ?? [:]

final class LayerlingLauncher: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    private let home = FileManager.default.homeDirectoryForCurrentUser
    private let editorURL = URL(string: (info["LayerlingURL"] as? String) ?? "http://127.0.0.1:3000/")!
    private let jobLabel = (info["LayerlingServerLabel"] as? String) ?? "com.layerling.local-server"
    private var pendingPath: String?
    private var editorWindow: NSWindow?
    private var editor: WKWebView?
    private var downloads: [WKDownload: URL] = [:]
    private let session: URLSession = {
        let configuration = URLSessionConfiguration.ephemeral
        configuration.timeoutIntervalForRequest = 1
        configuration.timeoutIntervalForResource = 2
        configuration.requestCachePolicy = .reloadIgnoringLocalCacheData
        return URLSession(configuration: configuration)
    }()

    private let window = NSWindow(
        contentRect: NSRect(x: 0, y: 0, width: 310, height: 128),
        styleMask: [.titled],
        backing: .buffered,
        defer: false
    )
    private var logs: URL { home.appendingPathComponent("Library/Logs/Layerling") }

    func applicationDidFinishLaunching(_ notification: Notification) {
        installMenu()
        showLoadingWindow()
        Task { @MainActor in
            await start()
        }
    }

    private func showLoadingWindow() {
        let label = NSTextField(labelWithString: "Starting Layerling")
        label.font = .systemFont(ofSize: 16, weight: .semibold)
        let spinner = NSProgressIndicator()
        spinner.style = .spinning
        spinner.controlSize = .regular
        spinner.isIndeterminate = true
        spinner.setAccessibilityLabel("Starting Layerling")

        let stack = NSStackView(views: [spinner, label])
        stack.orientation = .vertical
        stack.alignment = .centerX
        stack.spacing = 12
        stack.translatesAutoresizingMaskIntoConstraints = false
        let contentView = window.contentView!
        contentView.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.centerXAnchor.constraint(equalTo: contentView.centerXAnchor),
            stack.centerYAnchor.constraint(equalTo: contentView.centerYAnchor)
        ])

        window.title = "Layerling"
        window.center()
        window.makeKeyAndOrderFront(nil)
        spinner.startAnimation(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    @MainActor
    private func start() async {
        let started = ProcessInfo.processInfo.systemUptime
        if !(await responds()) {
            let commandError = await requestServer()
            let deadline = started + 30
            while !(await responds()) {
                guard ProcessInfo.processInfo.systemUptime < deadline else {
                    showError("Layerling didn't respond at \(editorURL.absoluteString).",
                              detail: commandError)
                    return
                }
                try? await Task.sleep(nanoseconds: 250_000_000)
            }
        }

        // Allow the native indicator to draw even when the server is already warm.
        let remaining = 1.25 - (ProcessInfo.processInfo.systemUptime - started)
        if remaining > 0 {
            try? await Task.sleep(nanoseconds: UInt64(remaining * 1_000_000_000))
        }

        openEditor()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }

    func application(_ application: NSApplication, open urls: [URL]) {
        for url in urls where url.scheme == "layerling-app" {
            var path: String?
            if url.host == "new" {
                var target = URLComponents()
                target.path = "/"
                target.queryItems = [URLQueryItem(name: "editor", value: "1")]
                if let marker = URLComponents(url: url, resolvingAgainstBaseURL: false)?
                    .queryItems?.first(where: { $0.name == "elkanaLaunch" })?.value {
                    target.queryItems?.append(URLQueryItem(name: "elkanaLaunch", value: marker))
                }
                if let project = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems?.first(where: { $0.name == "project" }) {
                    target.queryItems?.append(project)
                }
                path = target.string
            }
            if let editor {
                if let path, let target = URL(string: path, relativeTo: editorURL) {
                    editor.load(URLRequest(url: target))
                }
                editorWindow?.makeKeyAndOrderFront(nil)
                NSApp.activate(ignoringOtherApps: true)
            } else if path != nil {
                pendingPath = path
            }
        }
    }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        (editorWindow ?? window).makeKeyAndOrderFront(nil)
        return false
    }

    private func installMenu() {
        let main = NSMenu()
        let applicationItem = NSMenuItem()
        main.addItem(applicationItem)
        applicationItem.submenu = NSMenu()
        applicationItem.submenu?.addItem(withTitle: "Quit Layerling", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")

        let file = NSMenu(title: "File")
        let fileItem = main.addItem(withTitle: "File", action: nil, keyEquivalent: "")
        fileItem.submenu = file
        file.addItem(withTitle: "Close Window", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")

        let edit = NSMenu(title: "Edit")
        let editItem = main.addItem(withTitle: "Edit", action: nil, keyEquivalent: "")
        editItem.submenu = edit
        edit.addItem(withTitle: "Cut", action: Selector(("cut:")), keyEquivalent: "x")
        edit.addItem(withTitle: "Copy", action: Selector(("copy:")), keyEquivalent: "c")
        edit.addItem(withTitle: "Paste", action: Selector(("paste:")), keyEquivalent: "v")
        edit.addItem(withTitle: "Select All", action: #selector(NSResponder.selectAll(_:)), keyEquivalent: "a")
        NSApp.mainMenu = main
    }

    private func openEditor() {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .default()
        let view = WKWebView(frame: .zero, configuration: configuration)
        view.navigationDelegate = self
        view.uiDelegate = self
        view.allowsLinkPreview = false

        let visibleFrame = NSScreen.main?.visibleFrame.size ?? NSSize(width: 1200, height: 800)
        let frame = NSRect(x: 0, y: 0, width: min(1350, visibleFrame.width * 0.94),
                          height: min(900, visibleFrame.height * 0.9))
        let editorWindow = NSWindow(contentRect: frame, styleMask: [.titled, .closable, .miniaturizable, .resizable],
                                    backing: .buffered, defer: false)
        editorWindow.identifier = NSUserInterfaceItemIdentifier("LayerlingEditor")
        editorWindow.title = "Layerling"
        editorWindow.titleVisibility = .hidden
        editorWindow.titlebarAppearsTransparent = true
        editorWindow.isReleasedWhenClosed = false
        editorWindow.minSize = NSSize(width: 640, height: 450)
        editorWindow.contentView = view
        editorWindow.center()
        editorWindow.setFrameAutosaveName("LayerlingEditor")
        editorWindow.setFrameUsingName("LayerlingEditor")

        self.editorWindow = editorWindow
        editor = view
        let first = pendingPath.flatMap { URL(string: $0, relativeTo: editorURL) } ?? editorURL
        pendingPath = nil
        view.load(URLRequest(url: first))
    }

    private func isLocal(_ url: URL) -> Bool {
        url.scheme == editorURL.scheme && url.host == editorURL.host && url.port == editorURL.port
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else {
            decisionHandler(.cancel)
            return
        }
        if action.shouldPerformDownload {
            decisionHandler(.download)
        } else if isLocal(url) {
            if action.targetFrame == nil {
                decisionHandler(.cancel)
                webView.load(action.request)
            } else {
                decisionHandler(.allow)
            }
        } else if action.targetFrame?.isMainFrame == false {
            decisionHandler(.allow)
        } else {
            decisionHandler(.cancel)
            if action.navigationType == .linkActivated, ["http", "https"].contains(url.scheme ?? "") {
                NSWorkspace.shared.open(url)
            }
        }
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        if window.isVisible {
            editorWindow?.makeKeyAndOrderFront(nil)
            window.orderOut(nil)
        }
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        if window.isVisible {
            showError("Layerling couldn't load the editor.", detail: error.localizedDescription)
        }
    }

    func webView(_ webView: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let panel = NSOpenPanel()
        panel.allowsMultipleSelection = parameters.allowsMultipleSelection
        panel.canChooseDirectories = parameters.allowsDirectories
        panel.canChooseFiles = !parameters.allowsDirectories
        guard let editorWindow else {
            completionHandler(nil)
            return
        }
        panel.beginSheetModal(for: editorWindow) { response in
            completionHandler(response == .OK ? panel.urls : nil)
        }
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String,
                  completionHandler: @escaping (URL?) -> Void) {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        do {
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
            let name = (suggestedFilename as NSString).lastPathComponent
            let destination = directory.appendingPathComponent(["", ".", "..", "/"].contains(name) ? "Layerling Export" : name)
            downloads[download] = destination
            completionHandler(destination)
        } catch {
            completionHandler(nil)
            showFileError(error)
        }
    }

    func downloadDidFinish(_ download: WKDownload) {
        guard let temporaryFile = downloads.removeValue(forKey: download) else { return }
        guard let editorWindow else {
            try? FileManager.default.removeItem(at: temporaryFile.deletingLastPathComponent())
            return
        }
        let panel = NSSavePanel()
        panel.nameFieldStringValue = temporaryFile.lastPathComponent
        panel.canCreateDirectories = true
        panel.beginSheetModal(for: editorWindow) { response in
            defer { try? FileManager.default.removeItem(at: temporaryFile.deletingLastPathComponent()) }
            guard response == .OK, let destination = panel.url else { return }
            do {
                let manager = FileManager.default
                if manager.fileExists(atPath: destination.path) {
                    _ = try manager.replaceItemAt(destination, withItemAt: temporaryFile)
                } else {
                    try manager.moveItem(at: temporaryFile, to: destination)
                }
            } catch {
                self.showFileError(error)
            }
        }
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        if let file = downloads.removeValue(forKey: download) {
            try? FileManager.default.removeItem(at: file.deletingLastPathComponent())
        }
        if (error as NSError).code != NSURLErrorCancelled {
            showFileError(error)
        }
    }

    private func showFileError(_ error: Error) {
        guard let editorWindow else { return }
        let alert = NSAlert(error: error)
        alert.messageText = "Layerling couldn't save the file."
        alert.beginSheetModal(for: editorWindow)
    }

    private func responds() async -> Bool {
        let manifest = editorURL.appendingPathComponent("manifest.webmanifest")
        guard let (manifestData, manifestResponse) = try? await session.data(from: manifest),
              (manifestResponse as? HTTPURLResponse)?.statusCode == 200,
              manifestResponse.url == manifest,
              let info = try? JSONSerialization.jsonObject(with: manifestData) as? [String: Any],
              (info["short_name"] as? String)?.lowercased() == "layerling",
              let (page, pageResponse) = try? await session.data(from: editorURL),
              (pageResponse as? HTTPURLResponse)?.statusCode == 200,
              pageResponse.url?.absoluteString == editorURL.absoluteString,
              pageResponse.mimeType == "text/html" else {
            return false
        }
        return !page.isEmpty
    }

    private func requestServer() async -> String? {
        let domain = "gui/\(getuid())"
        let service = "\(domain)/\(jobLabel)"
        let plist = home.appendingPathComponent("Library/LaunchAgents/\(jobLabel).plist").path
        return await withCheckedContinuation { continuation in
            DispatchQueue.global(qos: .userInitiated).async {
                if Self.launchctl(["print", service]).status != 0 {
                    let result = Self.launchctl(["bootstrap", domain, plist])
                    if result.status != 0 && Self.launchctl(["print", service]).status != 0 {
                        continuation.resume(returning: result.error)
                        return
                    }
                }
                let result = Self.launchctl(["kickstart", service])
                continuation.resume(returning: result.status == 0 ? nil : result.error)
            }
        }
    }

    private static func launchctl(_ arguments: [String]) -> (status: Int32, error: String) {
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/bin/launchctl")
        process.arguments = arguments
        process.standardOutput = FileHandle.nullDevice
        let errors = Pipe()
        process.standardError = errors
        do {
            try process.run()
            let data = errors.fileHandleForReading.readDataToEndOfFile()
            process.waitUntilExit()
            return (process.terminationStatus, String(decoding: data, as: UTF8.self)
                .trimmingCharacters(in: .whitespacesAndNewlines))
        } catch {
            return (1, error.localizedDescription)
        }
    }

    @MainActor
    private func showError(_ message: String, detail: String?) {
        window.orderOut(nil)
        let alert = NSAlert()
        alert.alertStyle = .warning
        alert.messageText = message
        let explanation = detail.flatMap { $0.isEmpty ? nil : $0 + "\n\n" } ?? ""
        alert.informativeText = explanation + "Server logs are in \(logs.path)."
        alert.addButton(withTitle: "OK")
        alert.addButton(withTitle: "Open Logs")
        if alert.runModal() == .alertSecondButtonReturn {
            NSWorkspace.shared.open(logs)
        }
        NSApp.terminate(nil)
    }
}

let app = NSApplication.shared
let launcher = LayerlingLauncher()
app.delegate = launcher
app.setActivationPolicy(.regular)
app.run()
