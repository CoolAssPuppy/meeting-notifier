import AppKit
import SwiftUI

@MainActor
class AppDelegate: NSObject, NSApplicationDelegate {
    static weak var shared: AppDelegate?

    var statusItem: NSStatusItem?
    var settingsWindow: NSWindow?
    private var popover: NSPopover?
    var rightClickMenu: NSMenu?
    private let menuStyleStore = MenuStyleStore.shared
    private var menuBarUpdateTimer: Timer?
    private var eventMonitor: Any?
    var peekWindowPanel: PeekWindowPanel?
    var transcriptionBannerPanel: TranscriptionBannerPanel?
    var isRecordingIndicatorActive = false

    override init() {
        super.init()
        AppDelegate.shared = self
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        #if DEBUG
        // Unit tests use the app as their host. Starting the app here reads the
        // keychain, and a Debug build signed differently from the installed
        // copy gets a system access prompt that blocks the test runner.
        if ProcessInfo.processInfo.environment["XCTestConfigurationFilePath"] != nil,
           !CommandLine.arguments.contains("--uitesting") {
            return
        }
        #endif

        Telemetry.setup()

        TranscriptionCoordinator.recoverTranscriptIfNeeded()

        setupMenuBar()
        setupPopover()
        startMenuBarUpdates()
        NSApp.setActivationPolicy(.accessory)

        Telemetry.capture(.appLaunched)
        reportUpdateInstalledIfNeeded()

        #if MAC_APP_STORE
        // Finishes any tip StoreKit delivered while the app was closed.
        TipJar.shared.start()
        #else
        // Before the first calendar refresh, so the gate is answered from a
        // cached record rather than racing the launch validate.
        EntitlementManager.shared.start()
        #endif

        _ = NotificationManager.shared
        _ = KeyboardShortcutManager.shared
        _ = MeetingDetector.shared
        _ = TranscriptionCoordinator.shared
        #if !MAC_APP_STORE
        _ = UpdaterManager.shared
        #endif

        #if DEBUG
        if CommandLine.arguments.contains("--uitesting") {
            setupTestDataForUITesting()
        }
        handleUITestingArguments()
        #endif

        NotificationCenter.default.addObserver(self, selector: #selector(handleAddAccountRequest), name: .addAccountRequested, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(handleSettingsRequest), name: .settingsRequested, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(toggleDropdown), name: .toggleDropdown, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(handleAccountsDidUpdate), name: .accountsDidUpdate, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(showTranscriptionBanner), name: .transcriptionDidStart, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(hideTranscriptionBanner), name: .transcriptionDidStop, object: nil)
        NotificationCenter.default.addObserver(self, selector: #selector(handleEntitlementChanged), name: .entitlementChanged, object: nil)
    }

    func applicationWillTerminate(_ notification: Notification) {
        TranscriptionCoordinator.shared.emergencySave()
    }

    /// Fires `update.installed` when the short-version changes between
    /// launches. Silent on first ever launch. See Linear Bar's equivalent
    /// for rationale.
    private func reportUpdateInstalledIfNeeded() {
        let key = "com.strategicnerds.meetingnotifier.telemetry.lastLaunchedVersion"
        let defaults = UserDefaults.standard
        let current = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? ""
        let previous = defaults.string(forKey: key)
        defaults.set(current, forKey: key)
        guard let previous, !previous.isEmpty, previous != current else { return }
        Telemetry.capture(.updateInstalled, properties: ["from": previous, "to": current])
    }

    // MARK: - Setup

    private func setupMenuBar() {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)

        if let button = statusItem?.button {
            updateMenuBarText()
            button.target = self
            button.action = #selector(menuBarButtonClicked)
            // Without this the button only fires on left-mouse-up, and
            // `menuBarButtonClicked` would never see a right-click to route.
            button.sendAction(on: [.leftMouseUp, .rightMouseUp])
        }

        rightClickMenu = createRightClickMenu()
    }

    private func setupPopover() {
        popover = NSPopover()
        let hostingController = NSHostingController(rootView: CalendarDropdownView())
        popover?.contentViewController = hostingController
        popover?.behavior = .semitransient
        popover?.appearance = NSAppearance(named: .aqua)
    }

    private func startMenuBarUpdates() {
        menuBarUpdateTimer?.invalidate()
        menuBarUpdateTimer = Timer.scheduledTimer(withTimeInterval: 60, repeats: true) { [weak self] _ in
            Task { @MainActor in
                self?.updateMenuBarText()
            }
        }
    }

    // MARK: - Dropdown toggle

    /// The keyboard shortcut and the notification both open whichever dropdown
    /// the user picked, so the two styles behave the same everywhere.
    @objc func toggleDropdown() {
        if menuStyleStore.current == .classic {
            showClassicMenu()
        } else {
            togglePopover()
        }
    }

    @objc private func handleAccountsDidUpdate() {
        Task { @MainActor in
            updateMenuBarText()
        }
    }

    @objc private func menuBarButtonClicked() {
        let event = NSApp.currentEvent
        let isRightClick = event?.type == .rightMouseUp
            || (event?.modifierFlags.contains(.control) ?? false)

        if isRightClick {
            showRightClickMenu()
        } else {
            toggleDropdown()
        }
    }

    // MARK: - Classic menu

    private func showRightClickMenu() {
        guard let menu = rightClickMenu else { return }
        updateTranscriptionMenuItem(in: menu)
        applySystemAppearance(to: menu)
        present(menu: menu)
    }

    /// Built fresh on every click: meetings, countdowns and travel times all
    /// change between openings, and an `NSMenu` is a snapshot, not a live view.
    private func showClassicMenu() {
        // A popover left open from a style switch would otherwise sit under
        // the menu.
        closePopover()

        let menu = ClassicMenuBuilder.makeMenu(content: classicMenuContent(),
                                               actions: classicMenuActions())
        applySystemAppearance(to: menu)
        present(menu: menu)
        Telemetry.capture(.menuOpened, properties: ["style": MenuStyle.classic.rawValue])
    }

    /// Pops a menu from the status item, then detaches it so the next
    /// left-click still reaches `menuBarButtonClicked`.
    private func present(menu: NSMenu) {
        guard let statusItem else { return }
        statusItem.menu = menu
        statusItem.button?.performClick(nil)
        DispatchQueue.main.async { [weak statusItem] in
            statusItem?.menu = nil
        }
    }

    private func togglePopover() {
        guard statusItem?.button != nil else { return }
        if popover?.isShown == true {
            closePopover()
        } else {
            showPopover()
        }
    }

    // MARK: - Popover

    private func showPopover() {
        guard let button = statusItem?.button else { return }
        popover?.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)

        if let popoverWindow = popover?.contentViewController?.view.window {
            popoverWindow.level = .popUpMenu
        }

        startMonitoringForClicksOutsidePopover()
        MenuPromoRotation.shared.advanceForOpening()
        Telemetry.capture(.menuOpened, properties: ["style": MenuStyle.pretty.rawValue])
    }

    func closePopover() {
        popover?.performClose(nil)
        stopMonitoringForClicksOutsidePopover()
    }

    private func startMonitoringForClicksOutsidePopover() {
        eventMonitor = NSEvent.addGlobalMonitorForEvents(matching: [.leftMouseDown, .rightMouseDown]) { [weak self] _ in
            Task { @MainActor [weak self] in
                if self?.popover?.isShown == true {
                    self?.closePopover()
                }
            }
        }
    }

    private func stopMonitoringForClicksOutsidePopover() {
        if let monitor = eventMonitor {
            NSEvent.removeMonitor(monitor)
            eventMonitor = nil
        }
    }

    // MARK: - Account management

    @objc private func handleAddAccountRequest(_ notification: Notification) {
        closePopover()

        if let provider = notification.userInfo?["provider"] as? String {
            if provider == "google" {
                addGoogleAccount()
            } else if provider == "microsoft" {
                addMicrosoftAccount()
            }
        } else {
            addAccount()
        }
    }

    @objc private func handleSettingsRequest() {
        closePopover()
        openSettings()
    }

    @objc func addAccount() {
        let alert = NSAlert()
        alert.messageText = "Add Account"
        alert.informativeText = "Choose the type of account to add:"
        alert.addButton(withTitle: "Google")
        alert.addButton(withTitle: "Microsoft")
        alert.addButton(withTitle: "Cancel")

        let response = alert.runModal()

        if response == .alertFirstButtonReturn {
            addGoogleAccount()
        } else if response == .alertSecondButtonReturn {
            addMicrosoftAccount()
        }
    }

    /// Redraws the menu bar after a license activates or lapses.
    /// `CalendarDataManager` refreshes itself off the same notification; this
    /// covers the title, which is rendered from the event list rather than
    /// bound to it.
    @objc private func handleEntitlementChanged() {
        updateMenuBarText()
    }

    /// Brings up the main window with the paywall sheet on top. `MainView` hosts
    /// the sheet, because it is the only view guaranteed to exist by the time
    /// the notification lands.
    #if !MAC_APP_STORE
    func showPaywall(trigger: PaywallTrigger) {
        closePopover()
        Telemetry.capture(.paywallShown, properties: ["trigger": trigger.rawValue])
        showMainWindow()
        DrawerState.shared.openDrawer = .none
        NotificationCenter.default.post(name: .showPaywall, object: trigger)
    }
    #endif

    /// True when another calendar can be connected. False opens the paywall and
    /// tells the caller to stop, so the OAuth window never appears for an
    /// account that could not run anyway. The App Store build is free with no
    /// account limit.
    private func ensureCanAddAccount() -> Bool {
        #if MAC_APP_STORE
        return true
        #else
        if AppSettings.shared.canAddAnotherAccount { return true }
        showPaywall(trigger: .addAccount)
        return false
        #endif
    }

    @objc func addGoogleAccount() {
        // An early-out so the common "add a second calendar" case never opens a
        // browser it is going to refuse. `AuthManager` holds the real gate.
        guard ensureCanAddAccount() else { return }
        AuthManager.shared.addGoogleAccount { Self.reportAccountResult($0, provider: "google") }
    }

    @objc func addMicrosoftAccount() {
        // An early-out so the common "add a second calendar" case never opens a
        // browser it is going to refuse. `AuthManager` holds the real gate.
        guard ensureCanAddAccount() else { return }
        AuthManager.shared.addMicrosoftAccount { Self.reportAccountResult($0, provider: "microsoft") }
    }

    /// Repairs an account that already exists. Deliberately skips
    /// `ensureCanAddAccount`: this is not an add, and on the free tier the
    /// up-front check would refuse to let someone fix the account they own.
    /// `AuthManager` still gates on the extracted email, so this cannot be used
    /// to sneak a new account in.
    func reauthorizeAccount(_ account: CalendarAccount) {
        switch account.provider {
        case .google:
            AuthManager.shared.addGoogleAccount { Self.reportAccountResult($0, provider: "google") }
        case .microsoft:
            AuthManager.shared.addMicrosoftAccount { Self.reportAccountResult($0, provider: "microsoft") }
        }
    }

    /// Shared success/failure handling for every account authorization.
    /// The paywall rejection is silent here: `AuthManager` has already raised
    /// the sheet, and an alert on top of it would be two refusals for one click.
    private static func reportAccountResult(_ result: Result<CalendarAccount, Error>, provider: String) {
        Task { @MainActor in
            switch result {
            case .success:
                Telemetry.capture(.accountAdded, properties: ["provider": provider])
            case .failure(let error):
                Telemetry.capture(.accountSigninFailed, properties: ["provider": provider])
                guard !AuthManager.isPaywallRejection(error) else { return }
                let alert = NSAlert()
                alert.messageText = "Failed to Add Account"
                alert.informativeText = error.localizedDescription
                alert.alertStyle = .critical
                alert.runModal()
            }
        }
    }

    // MARK: - Updater

    #if !MAC_APP_STORE
    @objc func checkForUpdates() {
        UpdaterManager.shared.checkForUpdates()
    }
    #endif

    // MARK: - Settings / transcription drawers

    /// Opens the main window with the tip jar up. Only the App Store build
    /// sells tips, so the Developer ID build never shows a promo that calls this.
    func openTipJar() {
        closePopover()
        showMainWindow()
        DrawerState.shared.openDrawer = .none
        Task { @MainActor in
            // The main window must mount before it can receive the request.
            try? await Task.sleep(for: .milliseconds(50))
            NotificationCenter.default.post(name: .openTipJar, object: nil)
        }
    }

    @objc func openSettings() {
        showMainWindow()
        DrawerState.shared.open(.settings)
    }

    @objc func openMainWindow() {
        showMainWindow()
        DrawerState.shared.openDrawer = .none
    }

    func openTranscriptionDrawer() {
        showMainWindow()
        DrawerState.shared.open(.transcription)
    }

    private func showMainWindow() {
        // The popover sits at `.popUpMenu` level and keeps key status, so a
        // window opened from its footer would appear under it and never take
        // typing. Every route into the main window closes it first.
        closePopover()
        NSApp.activate(ignoringOtherApps: true)

        if let existingWindow = settingsWindow {
            existingWindow.makeKeyAndOrderFront(nil)
            existingWindow.orderFrontRegardless()
            return
        }

        let newWindow = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 920, height: 620),
            styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
            backing: .buffered,
            defer: false
        )
        newWindow.contentView = NSHostingView(rootView: MainView())
        newWindow.title = "Meeting Notifier"
        newWindow.titlebarAppearsTransparent = true
        newWindow.titleVisibility = .hidden
        newWindow.isMovableByWindowBackground = true
        newWindow.isReleasedWhenClosed = false
        newWindow.minSize = NSSize(width: 880, height: 580)
        newWindow.center()
        newWindow.makeKeyAndOrderFront(nil)
        newWindow.orderFrontRegardless()

        settingsWindow = newWindow
        newWindow.delegate = self
    }
}

// MARK: - NSWindowDelegate

extension AppDelegate: NSWindowDelegate {
    func windowWillClose(_ notification: Notification) {
        if let window = notification.object as? NSWindow, window == settingsWindow {
            settingsWindow = nil
        }
    }
}

// MARK: - Menu appearance

extension AppDelegate {
    func applySystemAppearance(to menu: NSMenu) {
        let isDarkMode = NSApp.effectiveAppearance.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua
        menu.appearance = NSAppearance(named: isDarkMode ? .darkAqua : .aqua)
    }
}
