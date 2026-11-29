# Meeting Notifier marketing assets

Mac App Store screenshots and app preview for Meeting Notifier. They follow the same approach as [Mail Notifier's set](https://github.com/CoolAssPuppy/mail-notifier/tree/main/marketing): the same navy gradient, brand mark in the top left, a large white caption on the left, and the app illustrated on the right. Everything is built by [reel](https://github.com/CoolAssPuppy/reel) from the scene in [video/launch/](video/launch/), the same one the Twitter clip uses. This handoff does not change App Store Connect.

Finished media is not stored in git. `reel build` writes the screenshots and `app-preview.mp4` to `Reel Renders/Meeting Notifier/App Store/` in Google Drive (in `~/Downloads/Reel Renders/Meeting Notifier/App Store/` on a machine without Google Drive for desktop). The set made by the old Pillow script is kept there too, for reference. The earlier icon explorations are in `Reel Renders/Meeting Notifier/Design/icon-options/`.

## Twitter launch clip

A 28.6 second clip for Twitter in 16:9, 1:1 and 9:16, built by [reel](https://github.com/CoolAssPuppy/reel) from [video/launch/](video/launch/). It follows the same script as the App Store set: hero, notifications, meeting tools, day at a glance, leave on time, transcription, end card.

- The UI is flat, never tilted. Meeting Notifier is a simple utility; reel's perspective camera is for complex apps.
- The motion comes from the interface and the type: captions build word by word with accent words in yellow, the reminder banner springs in, the status item counts down from 16m to 15m with a blur crossfade, the menu bar carries across four shots, the popover's cards fall into place, the other meetings dim while the lunch card's departure line opens, the waveform moves and the recording timer counts up. A slow glow drifts behind everything.
- The music is made in code ([soundtrack.mjs](video/launch/soundtrack.mjs)): a low drone, soft pads, singing bowls and quiet chimes, no drums, like Mail Notifier's clip. reel levels it to -15 LUFS.
- Colors come from [brand/brand.json](brand/brand.json): the navy gradient and yellow accent in `palette`, the Cylon theme in `ui`. The meetings are in [fixtures.mjs](video/launch/fixtures.mjs), the words and timing in [cues.mjs](video/launch/cues.mjs).

From the repository root, with reel installed:

```bash
reel build            # the three Twitter cuts, the App Store preview and the six App Store screenshots
reel build --stills   # also six 3840 x 2160 PNGs from the 16:9 cut, for image posts
reel build --only app-preview,app-store-screenshots   # only the App Store set
reel inspect --only app-store-screenshots --at 15.8   # one frame, for review
```

## Screenshots

Six 2560 × 1600 PNGs (16:10, an accepted Mac size), `App Store/stills/app-store-screenshots-01.png` to `-06.png`. They are frames of a 16:10 version of the scene ([launch-16x10.html](video/launch/launch-16x10.html)) at the still times in [cues.mjs](video/launch/cues.mjs), so they always match the video. Upload them in this order:

1. Hero: "Meeting Notifier keeps you prepared for meetings and organizes your daily life." App icon with today's agenda.
2. Notifications: "Get notified of upcoming meetings." The status item enlarged, and a native "Starts in 15 minutes" banner.
3. Meeting tools: "Works great with your meeting tools." Subtext "Just one click to start your meeting!" Google Meet, Zoom, Microsoft Teams, and Webex marks.
4. Day at a glance: "See your day at a glance." The menu bar popover.
5. Leave on time: "Know when to leave for meetings across town." The popover with the other meetings dimmed and the lunch card's "Leave at 12:32 PM to arrive in time" line.
6. Transcription: "Transcribe your online meetings." Subtext "Safe and secure using your on-device AI models." The recording banner and a waveform.

## App preview

`App Store/app-preview.mp4` uses the same frames as the 16:9 Twitter cut, encoded the way Apple asks: 28.6 s, 1920 × 1080, H.264 High at level 4.0, 30 fps, 11 Mbps constant bitrate, with the calm soundtrack as stereo AAC at 48 kHz. That meets Apple's [App Preview specs](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications/): 15 to 30 s, 1920 × 1080 landscape for Mac, 10 to 12 Mbps H.264.

It ends on reel's end card: the icon, the name, the tagline and the line "Free on the Mac App Store", with no Apple badge. A promotional end card may still be questioned in review. Apple's default poster frame is at 5 s, which lands mid-animation; about 14.6 s, with the full popover showing, is a better poster.

## What is illustrated

- The UI is redrawn from the app's own layout code, not captured: `CalendarDropdownView` in the default Cylon theme, `AppDelegate+MenuBar` for the status item, `TranscriptionBannerView`, and the notification strings in `NotificationManager`. Icons are simple stand-ins for SF Symbols.
- Meetings, names, and the address are scripted sample data. The clock reads 9:45 AM on Monday, December 14, 15 minutes before the first meeting, so the menu bar, notification, and popover countdowns agree.
- The menu bar shows the Apple menu, Finder menus, the status item "[meeting service icon] Design review (in 15m)", and the clock. It stays in place from the notification scene through the leave-time scene. In the video the countdown ticks from 16m to 15m as the reminder arrives.
- Slide 5 shows the leave time on the in-person meeting's card. The pretty popover draws this line: `MeetingRow` shows `DepartureLine` when travel-time alerts are on and the trip is known. It is plain muted text with the travel-mode icon, as in the app; the yellow outline around it is a highlight added for the screenshot.
- No Pro, subscription, or paywall UI appears anywhere. The app is free with an optional tip.

Apple's guidelines say previews should use footage of the app (2.3.4) and screenshots should show the app in use (2.3.3). Mail Notifier's set was illustrated the same way, and the owner chose to submit it first and re-record only if Apple objected. The same risk applies here.

## Checks before publishing

- Logo rights: the Meet, Zoom, and Teams marks come from the app's bundled `Resources/*.png`. The Webex mark is the [Simple Icons](https://simpleicons.org/?q=webex) path with an approximate blue-to-teal gradient; swap in Cisco's official mark if you have it.
- Transcription copy: the subtext promises on-device models. That is true for Apple's SpeechAnalyzer engine. The app also offers Deepgram and bring-your-own-key AI summaries, which run in the cloud. Make sure the listing doesn't overstate this.

## Real captures on the Mac mini

If Apple rejects the illustrated set, or for a genuine-UI recut, capture these on the Mac mini at 2880 × 1800 or 2560 × 1600 with the Cylon theme:

1. A Debug build launched with `--uitesting --show-dropdown`. It seeds five fixture meetings (Zoom, Meet, Teams) and opens the popover. Hide personal menu bar items first.
2. A real reminder notification for one of those meetings ("<title>" / "Starts in 5 minutes"), and the menu bar showing the next meeting's icon and title.
3. The popover with an in-person meeting that has an address and location access granted, showing its leave time. The fixtures have no locations, so this needs a test calendar event.
4. The transcription banner while recording a short test call, using Apple's on-device engine.
5. A 15 to 30 s screen recording of the same flow for the preview, exported at 1920 × 1080, 30 fps.
