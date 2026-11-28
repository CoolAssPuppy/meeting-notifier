//
//  SettingsDrawer.swift
//  MeetingNotifier
//
//  Copyright (c) 2026 Strategic Nerds. All rights reserved.
//

import SwiftUI

struct SettingsDrawer: View {
    let onClose: () -> Void

    @ObservedObject private var appSettings = AppSettings.shared
    @State private var telemetryOptIn: Bool = Telemetry.isOptedIn
    @Environment(\.theme) private var theme

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            header

            ScrollView(showsIndicators: false) {
                VStack(spacing: 14) {
                    generalCard
                    menuStyleCard
                    menuBarCard
                    meetingLinkCard
                    privacyCard
                    #if MAC_APP_STORE
                    TipCard()
                    #else
                    SubscriptionCard()
                    #endif
                    updatesCard
                    contactCard
                }
                .frame(maxWidth: 620)
                .frame(maxWidth: .infinity)
                .padding(.horizontal, 24)
                .padding(.vertical, 20)
            }
        }
        .background(theme.background)
        .clipShape(UnevenRoundedRectangle(bottomLeadingRadius: AppRadius.xxl, bottomTrailingRadius: AppRadius.xxl, style: .continuous))
        .shadow(color: Color.black.opacity(0.45), radius: 18, y: 8)
    }

    private var header: some View {
        HStack(spacing: AppSpacing.lg) {
            Text("Settings")
                .font(.system(size: 18, weight: .semibold))
                .foregroundStyle(theme.foreground)
            Spacer(minLength: 0)
            CloseButton(onClose: onClose)
        }
        .padding(.horizontal, 24)
        .padding(.vertical, 18)
        .overlay(alignment: .bottom) {
            Rectangle().fill(theme.divider).frame(height: 1)
        }
    }

    // MARK: - Cards

    private var generalCard: some View {
        AppCard("General") {
            VStack(spacing: AppSpacing.md) {
                AppSettingRow("Launch at login") {
                    Toggle("", isOn: $appSettings.launchAtLogin).toggleStyle(.switch).labelsHidden().tint(theme.primary)
                        .accessibilityLabel("Launch at login")
                }
                AppRowDivider()
                AppSettingRow("Double-booking preference") {
                    Picker("", selection: $appSettings.doubleBookingPreference) {
                        ForEach(DoubleBookingPreference.allCases) { pref in
                            Text(pref.rawValue).tag(pref)
                        }
                    }
                    .appBoxedPicker(width: 220)
                    .accessibilityLabel("Double-booking preference")
                }
                AppRowDivider()
                AppSettingRow("Mute sounds") {
                    Toggle("", isOn: $appSettings.muteSounds).toggleStyle(.switch).labelsHidden().tint(theme.primary)
                        .accessibilityLabel("Mute sounds")
                }
                AppRowDivider()
                AppSettingRow("Send anonymous usage data") {
                    Toggle("", isOn: Binding(
                        get: { telemetryOptIn },
                        set: { newValue in
                            telemetryOptIn = newValue
                            Telemetry.setOptedIn(newValue)
                        }
                    )).toggleStyle(.switch).labelsHidden().tint(theme.primary)
                        .accessibilityLabel("Send anonymous usage data")
                }
            }
        }
    }

    private var menuStyleCard: some View {
        AppCard("Appearance") {
            VStack(alignment: .leading, spacing: 0) {
                AppSettingRow("Theme") {
                    ThemeSelector()
                }

                AppRowDivider().padding(.vertical, 12)

                Text("Dropdown style")
                    .font(.system(size: 13, weight: .medium))
                    .foregroundStyle(theme.foreground)
                    .padding(.bottom, 10)

                MenuStylePicker()
            }
        }
        .clipShape(RoundedRectangle(cornerRadius: AppRadius.xl, style: .continuous))
    }

    private var menuBarCard: some View {
        AppCard("Menu bar") {
            VStack(spacing: AppSpacing.md) {
                AppSettingRow("Display mode") {
                    Picker("", selection: $appSettings.menuBarDisplayMode) {
                        ForEach(MenuBarDisplayMode.allCases) { m in
                            Text(m.rawValue).tag(m)
                        }
                    }.appBoxedPicker(width: 180)
                        .accessibilityLabel("Display mode")
                }
                AppRowDivider()
                AppSettingRow("Show icon") {
                    Toggle("", isOn: $appSettings.menuBarShowIcon).toggleStyle(.switch).labelsHidden().tint(theme.primary)
                        .accessibilityLabel("Show icon")
                }
                AppRowDivider()
                AppSettingRow("Show title") {
                    Toggle("", isOn: $appSettings.menuBarShowTitle).toggleStyle(.switch).labelsHidden().tint(theme.primary)
                        .accessibilityLabel("Show title")
                }
                AppRowDivider()
                AppSettingRow("Show countdown") {
                    Toggle("", isOn: $appSettings.menuBarShowCountdown).toggleStyle(.switch).labelsHidden().tint(theme.primary)
                        .accessibilityLabel("Show countdown")
                }
                AppRowDivider()
                AppSettingRow("Urgent threshold") {
                    HStack(spacing: 4) {
                        // Outside the Stepper: `labelsHidden` would hide it.
                        Text("\(appSettings.menuBarThresholdMinutes) min")
                            .font(.system(size: 12, weight: .medium))
                            .foregroundStyle(theme.foreground)
                            .monospacedDigit()
                        Stepper("Urgent threshold", value: $appSettings.menuBarThresholdMinutes, in: 1...60)
                            .labelsHidden()
                            .accessibilityValue("\(appSettings.menuBarThresholdMinutes) minutes")
                    }
                }
            }
        }
    }

    private var privacyCard: some View {
        AppCard("Privacy") {
            VStack(spacing: AppSpacing.md) {
                AppSettingRow("Sync settings to iCloud") {
                    Toggle("", isOn: $appSettings.settingsSyncEnabled).toggleStyle(.switch).labelsHidden().tint(theme.primary)
                        .accessibilityLabel("Sync settings to iCloud")
                }
                AppRowDivider()
                AppSettingRow("Privacy policy") {
                    Link(destination: URL.required("https://www.strategicnerds.com/apps/meetingnotifier/privacy")) {
                        Text("View")
                            .font(.system(size: 12, weight: .medium))
                            .foregroundStyle(theme.primary)
                    }
                    .buttonStyle(.plain)
                }
            }
        }
    }

    private var meetingLinkCard: some View {
        AppCard("Meeting links") {
            VStack(spacing: AppSpacing.md) {
                AppSettingRow("Open links in") {
                    Picker("", selection: $appSettings.defaultMeetApp) {
                        ForEach(MeetAppType.availableApps) { app in
                            Text(app.rawValue).tag(app)
                        }
                    }.appBoxedPicker(width: 200)
                        .accessibilityLabel("Open links in")
                }
                AppRowDivider()
                AppSettingRow("Map provider") {
                    Picker("", selection: $appSettings.preferredMapProvider) {
                        ForEach(MapProvider.allCases) { m in
                            Text(m.rawValue).tag(m)
                        }
                    }.appBoxedPicker(width: 160)
                        .accessibilityLabel("Map provider")
                }
                AppRowDivider()
                AppSettingRow("Travel time alerts") {
                    Toggle("", isOn: $appSettings.showTravelTimeAlerts).toggleStyle(.switch).labelsHidden().tint(theme.primary)
                        .accessibilityLabel("Travel time alerts")
                }
            }
        }
    }

    private var versionRow: some View {
        AppSettingRow("Current version") {
            Text(Bundle.main.appVersionString)
                .font(.system(size: 11, design: .monospaced))
                .foregroundStyle(theme.foreground)
        }
    }

    #if MAC_APP_STORE
    /// The App Store delivers updates, so there is nothing to check here.
    private var updatesCard: some View {
        AppCard("Version") { versionRow }
    }
    #else
    private var updatesCard: some View {
        AppCard("Updates") {
            VStack(spacing: AppSpacing.md) {
                AppSettingRow("Automatically check for updates") {
                    Toggle("", isOn: Binding(
                        get: { UpdaterManager.shared.automaticallyChecksForUpdates },
                        set: { UpdaterManager.shared.automaticallyChecksForUpdates = $0 }
                    ))
                    .labelsHidden()
                    .accessibilityLabel("Automatically check for updates")
                    .toggleStyle(.switch)
                    .controlSize(.small)
                    .tint(theme.primary)
                }

                AppRowDivider()

                versionRow

                AppRowDivider()

                Button { UpdaterManager.shared.checkForUpdates() } label: {
                    Text("Check for updates…")
                        .font(.system(size: 12, weight: .medium))
                        .foregroundStyle(theme.foreground)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 8)
                        .background(
                            RoundedRectangle(cornerRadius: AppRadius.md, style: .continuous)
                                .strokeBorder(theme.borderStrong, lineWidth: 1)
                        )
                }
                .buttonStyle(.plain)
            }
        }
    }
    #endif

    private var contactCard: some View {
        AppCard("Contact") {
            VStack(alignment: .leading, spacing: 10) {
                contactRow(
                    iconView: AnyView(
                        Image(systemName: "ladybug.fill")
                            .font(.system(size: 12))
                            .foregroundStyle(theme.muted)
                    ),
                    title: "bugs@strategicnerds.com",
                    url: "mailto:bugs@strategicnerds.com"
                )
                contactRow(
                    iconView: AnyView(
                        Image("GitHubMark")
                            .renderingMode(.template)
                            .resizable()
                            .scaledToFit()
                            .frame(width: 13, height: 13)
                            .foregroundStyle(theme.muted)
                    ),
                    title: "coolasspuppy/meeting-notifier",
                    url: "https://github.com/coolasspuppy/meeting-notifier"
                )
                contactRow(
                    iconView: AnyView(
                        Image(systemName: "book.closed.fill")
                            .font(.system(size: 12))
                            .foregroundStyle(theme.muted)
                    ),
                    title: "Buy my book",
                    url: "https://www.strategicnerds.com/picksandshovels"
                )
            }
        }
    }

    private func contactRow(iconView: AnyView, title: String, url: String) -> some View {
        Link(destination: URL.required(url)) {
            HStack(spacing: 8) {
                iconView
                    .frame(width: 16, alignment: .center)
                Text(title)
                    .font(.system(size: 12))
                    .foregroundStyle(theme.primary)
            }
        }
        .buttonStyle(.plain)
    }
}

