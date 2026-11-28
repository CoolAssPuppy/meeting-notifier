# Mac App Store build (free, tip jar)

## Plan
- [x] Add a sandboxed Store target (`MeetingNotifier/Store/project.yml`, `MAC_APP_STORE`) that leaves out Polar, Sparkle, and the paywall, following Mail Notifier's `Store/` setup.
- [x] Make the Store build free with unlimited accounts and add a US$4.99 consumable tip card (`com.strategicnerds.meetingnotifier.tip`).
- [x] Store-only fixes: data protection keychain, no update menu or Settings card, time-sensitive notification entitlement.
- [x] Both builds: privacy manifest, Privacy Policy link, rewritten permission strings, location asked only for a meeting with an address and only with travel alerts on, speech permission only for Apple's engine, consent before Deepgram or AI summaries, launch at login no longer synced.
- [x] Requested UI: no option captions in Settings, a single "+" at the bottom left of the sidebar, Transcription before Settings, and the real app icon in the window.
- [x] Build both targets, run the tests, and inspect the Store build's sidebar, Settings, and Transcription drawer.

## Decisions
- Polar and Sparkle stay in the Developer ID build until the App Store version is approved. The Store build has neither. "Free, unlimited accounts" applies to the Store build now and to everyone once Polar is retired.
- Store version 2.1.0 (2059): above every earlier upload, including the 2.0 TestFlight train and build 2058. The App Store Connect draft is still named 1.0.
- Transcription auto-start ("Auto-offer on join") defaults to off in the Store build (Guideline 2.5.14), so nothing records until the person turns it on or starts a transcription. The Developer ID build keeps its default. A saved or iCloud-synced choice still wins. The engine itself is unchanged.
- PostHog stays opt-out and is declared in the privacy manifest.
- System audio now uses a Core Audio process tap instead of ScreenCaptureKit, in both builds. The only permission it asks for is System Audio Recording (`NSAudioCaptureUsageDescription`), the first time a transcription starts. Screen Recording is never requested. Tap setup runs off the main thread, and `MeetingDetector` skips the tap's private device, so the app keeps responding while the prompt is open. If capture fails or is denied, transcription continues with the microphone only.

## Review
- `xcodebuild test` passed 217 tests. The Developer ID Debug build and the Store Release build passed. The Store bundle has no Sparkle framework, no Polar, license key, or update feed strings, and ships `PrivacyInfo.xcprivacy`.
- A signed Store archive succeeded with the development profile, which already carries every Store entitlement. Export failed: the only App Store Connect key on the Mac mini cannot create Mac App Store distribution profiles (cloud signing permission). An Admin key is needed to export or upload.
- The Mac mini is not a registered device, so the development-signed archive cannot launch here. UI checks used an ad hoc signed, sandboxed Debug build with sample example.com accounts.
- Core Audio tap, in an ad hoc signed, sandboxed Store build: TCC logged one `kTCCServiceAudioCapture` prompt for the app, and only when the tap started. coreaudiod made one silent Screen Recording preflight query (no prompt). The main thread stayed in its event loop while the prompt was open. Audio flowing after "Allow" is not verified, because nobody was at the Mac mini to click it. `.amp/in/tap-probe/` keeps the probe build (run with `--tap-probe`; it writes peak levels to the container's `tmp/tap-probe.txt`).
- Not verified: the tip purchase (the product does not exist yet), keychain reads and OAuth in the signed sandbox, and transcription capture in the sandbox.

# UI cleanup (cleanup-ui)

## Theme animation containment
- [x] Keep the selected circle's spring motion within the Appearance card by clipping at the card edge.
- [x] Tune the selection spring while keeping a visible bounce and enough room for all expanded choices.
- [x] Parse changed Swift, then coordinate build, tests, and a live UI check.

Swift parse and `git diff --check` passed. The final test suite passed 200/200 (`/tmp/meeting-notifier-ui-review/contained-theme-test.xcresult`) and the Debug build passed (`/tmp/meeting-notifier-ui-review/contained-theme-build.log`). The user reviewed the final picker before release.

## Compact theme selector
- [x] Replace the Settings theme picker with a theme name and color circle at the right edge.
- [x] Show theme choices to the left on hover or click, update the theme on selection, and collapse with motion that honors Reduce Motion.
- [x] Make the trigger and choices usable with keyboard and VoiceOver in code.
- [x] Parse changed Swift, then coordinate the Xcode build and UI check.

Changed Swift parsed and `git diff --check` passed. The final test suite and build passed. Expanded and selected states were captured from a debug build in the shared screenshots directory; the user reviewed the final containment change before release.

## Release readiness for 1.6.0
- [x] Run the full Meeting Notifier test suite and retain the result bundle.
- [x] Run available lint or static checks, then a clean build.
- [x] Inspect the selector in the running app if the desktop is available.
- [x] Publish 1.6.0 with the requested note and verify the live feed.

Final release-file checks: `xcodebuild test` passed 200 tests, with `/tmp/meeting-notifier-ui-review/release-1.6.0-final.xcresult`. A Debug build passed. The public appcast shows 1.6.0, build 23, and the exact note “Some UI cleanup.” The signed DMG and its remote enclosure both have 4,582,750 bytes. Focused SwiftLint on `ThemeSelector.swift` passed. Whole-repo SwiftLint exited 2 with 53 existing errors in other project files; this repo does not require it for release.

## Plan
- [x] Remove repeated account status and decorative controls from the meeting popover while keeping meeting and calendar actions available.
- [x] Put appearance in Settings and arrange settings in one readable column without dropping a setting.
- [x] Check labels, empty states, and the Classic menu for parity in source.
- [x] Run the repository's test and build checks, inspect the app, and keep an artifact.

## Review
- The popover keeps its meeting and calendar actions. Quit is in More options, and theme selection is in Settings > Appearance.
- Settings keeps every existing card and control in a centered single column. Hidden control labels now have accessibility names.
- `git diff --check`, a Debug build, and `xcodebuild test` passed. The final test run executed 200 tests with zero failures; see `/tmp/meeting-notifier-ui-review/cleanup-test-final.log` and its `.xcresult`. One older transcription test had contradicted the hard-timeout behavior and was corrected before the passing run.
- The edited Settings and dropdown content were captured from the running debug app in `/Users/prashant/.codex/visualizations/2026/11/08/01a1b9c1-dfc3-7aa1-8a2e-b771e8dc5c85/screenshots`. The dropdown uses a temporary preview window with test meetings; direct menu bar placement remains to check. The preview code was removed, a normal build passed, and the installed app and saved settings were restored.

# Pretty vs Classic dropdown

Port the two-style menu structure from mail-notifier. Pretty is the existing
themed SwiftUI popover. Classic is a plain `NSMenu` that follows the system
light/dark appearance.

## Plan

- [ ] `Models/MenuStyleStore.swift` — `MenuStyle` enum (pretty/classic) plus a
      UserDefaults-backed singleton, matching `ThemeStore`'s shape.
- [ ] `TelemetryEvent` — add `menu_style_changed`.
- [ ] `Views/ClassicMenuBuilder.swift` — builds the classic dropdown: day
      sections, one row per meeting, a flyout per meeting whose first item is
      "Join Google Meet" / "Join Zoom" / etc.
- [ ] `Views/ClassicMenuFooterView.swift` — AppKit icon strip at the bottom
      (refresh, window, settings, transcription, quit).
- [ ] `Views/Components/MenuStylePicker.swift` — two tiles with miniatures.
- [ ] `AppDelegate+Menu.swift` — becomes the right-click menu only; the meeting
      rows move to `ClassicMenuBuilder`.
- [ ] `AppDelegate.swift` — route left-click by style, right-click to the
      right-click menu.
- [ ] `SettingsDrawer.swift` — a "Dropdown style" card holding the picker.
- [ ] Add all new files to `project.pbxproj`.
- [ ] Build and run the test suite.

## Day vs day-ahead

"Today" lists the meetings left today. Once nothing is left today, the Today
section drops out entirely and Tomorrow leads the menu, so an evening click
shows the day ahead rather than an empty header.

## Review

(filled in when the work lands)

## Review (2026-08-05)

Done. `MenuStyleStore` persists the choice in UserDefaults, matching
`ThemeStore`. Left-click routes through `toggleDropdown()`, so the keyboard
shortcut and the notification honour the style too. Right-click now has its own
menu (it had none before) and the previously dead `createNativeMenu` became it.

The classic dropdown gets its day split for free: `CalendarDataManager` already
filters events through `EventWindow`, which drops tomorrow before 5 PM.

Not done: the test runner fails to launch (`test runner hung before
establishing connection`) on clean `main` as well, so it is not from this work.

## Menu fixes, calendar dots, quit button, icons (2026-11-17)

- [x] Close the popover before opening the main window, settings or transcription (`AppDelegate.showMainWindow`)
- [x] Mini calendar: multi-select calendar chips, saved between openings
- [x] Mini calendar: colored dot per selected calendar on days with events; past days and finished-today calendars muted
- [x] `CalendarDayDots` logic, failure list and 17 tests written before the code
- [x] Quit control back to a power icon with a tooltip (Meeting Notifier, Linear Bar, Mail Notifier; Link Bar already had it)
- [x] 60 icon options in Paper, page "Meeting Notifier icons"
- [ ] Check the popover and drawer in the running Debug build

### Review
- Unit tests: 213 pass. `SettingsSyncToggleTests` was skipped: it reads the real keychain and waits on a macOS access prompt on this machine.
- Unit-test runs now return early from `applicationDidFinishLaunching` (Debug only) so the test host does not hit the same prompt.
- Google event fetch has no pagination; a calendar with more than 250 events in the visible six weeks would lose dots past that.
