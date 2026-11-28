//
//  ThirdPartyConsent.swift
//  MeetingNotifier
//
//  Copyright (c) 2026 Strategic Nerds. All rights reserved.
//
//  Explicit, per-service permission before meeting audio or transcripts leave
//  the Mac. App Review Guideline 5.1.2(i) requires naming the third party,
//  including third-party AI, saying what is sent, and asking first.
//

import AppKit

@MainActor
enum ThirdPartyConsent {
    struct Recipient {
        let id: String
        let name: String
        let sends: String
        let privacyPolicy: URL
    }

    static func recipient(for engine: TranscriptionEngineType) -> Recipient? {
        switch engine {
        case .apple, .wispr:
            return nil
        case .deepgram:
            return Recipient(
                id: "deepgram",
                name: "Deepgram",
                sends: "the live audio from your microphone and your meeting app, including other people's voices",
                privacyPolicy: URL.required("https://deepgram.com/privacy")
            )
        }
    }

    static func recipient(for platform: SummarizationPlatform) -> Recipient {
        let sends = "the meeting transcript and title after each meeting"
        switch platform {
        case .openai:
            return Recipient(id: "openai", name: "OpenAI", sends: sends,
                             privacyPolicy: URL.required("https://openai.com/policies/privacy-policy"))
        case .anthropic:
            return Recipient(id: "anthropic", name: "Anthropic", sends: sends,
                             privacyPolicy: URL.required("https://www.anthropic.com/legal/privacy"))
        case .gemini:
            return Recipient(id: "gemini", name: "Google Gemini", sends: sends,
                             privacyPolicy: URL.required("https://policies.google.com/privacy"))
        }
    }

    /// Device-local on purpose: permission given on one Mac is not permission
    /// given on another.
    static func isGranted(_ recipient: Recipient) -> Bool {
        UserDefaults.standard.bool(forKey: key(recipient))
    }

    /// Asks once and remembers the answer. Returns true only after "Allow".
    static func request(_ recipient: Recipient) -> Bool {
        if isGranted(recipient) { return true }

        NSApp.activate()
        let alert = NSAlert()
        alert.messageText = "Send meeting data to \(recipient.name)?"
        alert.informativeText = """
            Meeting Notifier will send \(recipient.sends) to \(recipient.name), using your API key. \
            \(recipient.name) handles that data under its own privacy policy. \
            Make sure everyone in the meeting agrees to be recorded.
            """
        alert.addButton(withTitle: "Allow")
        alert.addButton(withTitle: "Cancel")
        alert.addButton(withTitle: "Privacy Policy")

        switch alert.runModal() {
        case .alertFirstButtonReturn:
            UserDefaults.standard.set(true, forKey: key(recipient))
            return true
        case .alertThirdButtonReturn:
            NSWorkspace.shared.open(recipient.privacyPolicy)
            return false
        default:
            return false
        }
    }

    private static func key(_ recipient: Recipient) -> String {
        "thirdPartyConsent.\(recipient.id)"
    }
}
