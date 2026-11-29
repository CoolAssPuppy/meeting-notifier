# Meeting Notifier marketing assets

Mac App Store screenshots and app preview for Meeting Notifier. They follow the same approach as [Mail Notifier's set](https://github.com/CoolAssPuppy/mail-notifier/tree/main/marketing): the same navy gradient, brand mark in the top left, a large white caption on the left, and the app illustrated on the right. Everything is drawn with Pillow and encoded with ffmpeg by [tools/render.py](tools/render.py). This handoff does not change App Store Connect.

Finished media is not stored in git. The screenshots and `app-preview.mp4` are in Google Drive under `Reel Renders/Meeting Notifier/App Store/`, where `tools/render.py` writes them (in `~/Downloads/Reel Renders/Meeting Notifier/App Store/` on a machine without Google Drive for desktop). The earlier icon explorations are in `Reel Renders/Meeting Notifier/Design/icon-options/`.

## Twitter launch clip

A 28.6 second clip for Twitter in 16:9, 1:1 and 9:16, built by [reel](https://github.com/CoolAssPuppy/reel) from [video/launch/](video/launch/). It follows the same script as the App Store set: hero, notifications, meeting tools, day at a glance, leave on time, transcription, end card.

- The UI is flat, never tilted. Meeting Notifier is a simple utility; reel's perspective camera is for complex apps.
- The motion comes from the interface and the type: captions build word by word with accent words in yellow, the reminder banner springs in, the status item counts down from 16m to 15m with a blur crossfade, the menu bar carries across four shots, the popover's cards fall into place, the other meetings dim while the lunch card's departure line opens, the waveform moves and the recording timer counts up. A slow glow drifts behind everything.
- The music is made in code ([soundtrack.mjs](video/launch/soundtrack.mjs)): a low drone, soft pads, singing bowls and quiet chimes, no drums, like Mail Notifier's clip. reel levels it to -15 LUFS.
- Colors come from [brand/brand.json](brand/brand.json): the navy gradient and yellow accent in `palette`, the Cylon theme in `ui`. The meetings are in [fixtures.mjs](video/launch/fixtures.mjs), the words and timing in [cues.mjs](video/launch/cues.mjs).

From the repository root, with reel installed:

```bash
reel build            # three videos in Reel Renders/Meeting Notifier/ in Google Drive
reel build --stills   # also six 3840 x 2160 PNGs from the 16:9 cut
reel inspect --only launch-16x9 --at 15.8   # one frame, for review
```

Rendered video stays out of git. The App Store screenshots and preview below still come from `tools/render.py` until reel can write 2560 x 1600 stills and Apple's preview encode.

## Screenshots

Six 2560 × 1600 PNGs (16:10, an accepted Mac size). Upload them in this order:

1. Hero (`screenshots/01-hero.png`): "Meeting Notifier keeps you prepared for meetings and organizes your daily life." App icon with today's agenda.
2. Notifications (`screenshots/02-notify.png`): "Get notified of upcoming meetings." A native "Starts in 15 minutes" banner, and the menu bar's status item enlarged below the bar.
3. Meeting tools (`screenshots/03-tools.png`): "Works great with your meeting tools." Subtext "Just one click to start your meeting!" Google Meet, Zoom, Microsoft Teams, and Webex marks.
4. Day at a glance (`screenshots/04-day.png`): "See your day at a glance." The menu bar popover.
5. Leave on time (`screenshots/05-leave.png`): "Know when to leave for meetings across town." The menu bar popover, with the in-person lunch showing "Leave at 12:32 PM to arrive in time."
6. Transcription (`screenshots/06-transcribe.png`): "Transcribe your online meetings." Subtext "Safe and secure using your on-device AI models." A large waveform with the recording banner.

## App preview

`app-preview.mp4` ends on the icon, the name, and Apple's official Mac App Store badge, like Mail Notifier's approved preview. A badge end card is more likely to be questioned in review than a plain one.

It is 29.2 s, 1920 × 1080, H.264 High at level 4.0, 30 fps progressive, about 11 Mbps constant bitrate, with a silent stereo AAC track (256 kbps nominal, 48 kHz). That meets Apple's [App Preview specs](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications/): 15 to 30 s, 1920 × 1080 landscape for Mac, 10 to 12 Mbps H.264. Mail Notifier's preview was about 0.28 Mbps; this one fixes that.

Scenes follow the screenshots: hero (0 to 4 s), notifications (4 to 8.6 s), meeting tools (8.6 to 12.4 s), popover (12.4 to 17 s), leave time (17 to 21.8 s), transcription (21.8 to 26.4 s), end card (26.4 to 29.2 s). Apple's default poster frame is at 5 s, which lands mid-animation. A good poster frame is about 15.5 s, where the full popover is showing.

## What is illustrated

- The UI is redrawn from the app's own layout code, not captured: `CalendarDropdownView` in the default Cylon theme, `AppDelegate+MenuBar` for the status item, `TranscriptionBannerView`, and the notification strings in `NotificationManager`. Icons are simple stand-ins for SF Symbols.
- Meetings, names, and the address are scripted sample data. The clock reads 9:45 AM on Monday, December 14, 15 minutes before the first meeting, so the menu bar, notification, and popover countdowns agree.
- The menu bar is a full macOS bar: Apple menu, Finder menus, the status item "[meeting service icon] Design review (in 15m)", battery, Wi-Fi, Spotlight, Control Center, and the clock. It stays in place from the notification scene through the leave-time scene. In the video the countdown ticks from 16m to 15m as the reminder arrives.
- Slide 5 shows the leave time as a yellow "Leave at 12:32 PM to arrive in time" chip on the in-person meeting's card. The pretty popover does draw this line: `MeetingRow` shows `DepartureLine` when travel-time alerts are on and the trip is known. In the app it is plain muted text with the travel-mode icon, and it turns to the warning color only once it is time to leave. The Twitter clip draws it that way; the screenshot's yellow chip is a stylized version.
- No Pro, subscription, or paywall UI appears anywhere. The app is free with an optional tip.

Apple's guidelines say previews should use footage of the app (2.3.4) and screenshots should show the app in use (2.3.3). Mail Notifier's set was illustrated the same way, and the owner chose to submit it first and re-record only if Apple objected. The same risk applies here.

## Checks before publishing

- Logo rights: the Meet, Zoom, and Teams marks come from the app's bundled `Resources/*.png`. The Webex mark is the [Simple Icons](https://simpleicons.org/?q=webex) path with an approximate blue-to-teal gradient; swap in Cisco's official mark if you have it.
- Transcription copy: the subtext promises on-device models. That is true for Apple's SpeechAnalyzer engine. The app also offers Deepgram and bring-your-own-key AI summaries, which run in the cloud. Make sure the listing doesn't overstate this.
- The end card uses Apple's unmodified black badge from [tools/mac-app-store-badge.svg](tools/mac-app-store-badge.svg), static, per Apple's marketing guidelines.

## Real captures on the Mac mini

If Apple rejects the illustrated set, or for a genuine-UI recut, capture these on the Mac mini at 2880 × 1800 or 2560 × 1600 with the Cylon theme:

1. A Debug build launched with `--uitesting --show-dropdown`. It seeds five fixture meetings (Zoom, Meet, Teams) and opens the popover. Hide personal menu bar items first.
2. A real reminder notification for one of those meetings ("<title>" / "Starts in 5 minutes"), and the menu bar showing the next meeting's icon and title.
3. The popover with an in-person meeting that has an address and location access granted, showing its leave time. The fixtures have no locations, so this needs a test calendar event.
4. The transcription banner while recording a short test call, using Apple's on-device engine.
5. A 15 to 30 s screen recording of the same flow for the preview, exported at 1920 × 1080, 30 fps.

## Regenerate

From the repository root:

```bash
uv run --no-project --with pillow --with numpy python marketing/tools/render.py all
```

Output goes to the Drive folder above, never into the repository; `REEL_OUT=<folder>` writes to `<folder>/App Store/` instead. Targets are `stills`, `video`, `all`, and `frame:<seconds>` (one video frame to `/tmp` for review). Rendering needs FreeSans (`fonts-freefont-ttf`), ImageMagick, and ffmpeg.
