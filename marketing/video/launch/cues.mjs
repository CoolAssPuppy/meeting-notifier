// The one clock for the Meeting Notifier launch clip. The picture (launch.mjs), the music
// (soundtrack.mjs) and reel's motion check all read this list, so a change here moves all
// three together. Times are seconds from the start of the video.
//
// The script is the one the App Store set uses (marketing/README.md): hero, notifications,
// meeting tools, day at a glance, leave on time, transcription, end card. It is shown flat:
// Meeting Notifier is a simple utility, so the UI is never tilted. Every shot is a "hold" for
// reel's motion check; the interface and the type are the motion.
//
// shots    what is on screen; `caption` is its line (*words* in the accent color, {name}
//          from brand.json), `sub` a smaller second line; `events` are moments inside the
//          shot, in seconds from its start
// hits     beats the music lands on
// stills   times for `reel build --stills` (3840x2160 PNGs for Twitter image posts)

const shots = [
  { id: "hero", start: 0, end: 4.0, move: "hold", caption: "{name} keeps you prepared for meetings and organizes your *daily life.*", events: { icon: 0.3, chips: 1.0 } },
  { id: "notify", start: 4.0, end: 8.4, move: "hold", caption: "Get notified of *upcoming meetings.*", events: { bar: 0, callout: 0.5, tick: 1.3, banner: 1.55 } },
  { id: "tools", start: 8.4, end: 12.0, move: "hold", caption: "Works great with your *meeting tools.*", sub: "Just one click to start your meeting!", events: { tiles: 0.4, sub: 1.3 } },
  { id: "day", start: 12.0, end: 16.6, move: "hold", caption: "See your day at a *glance.*", low: true, events: { open: 0.35, cards: 0.55 } },
  { id: "leave", start: 16.6, end: 20.6, move: "hold", caption: "Know when to leave for meetings *across town.*", low: true, events: { focus: 0.25, leave: 0.9 } },
  { id: "transcribe", start: 20.6, end: 24.8, move: "hold", caption: "Transcribe your *online meetings.*", sub: "Safe and secure using your on-device AI models.", events: { wave: 0.25, banner: 0.7, lock: 1.5 } },
  { id: "end", start: 24.8, end: 28.6, move: "hold", kind: "end" },
];

const at = (id, event) => {
  const s = shots.find((x) => x.id === id);
  return Math.round((s.start + s.events[event]) * 1000) / 1000;
};

/** Gap between the agenda chips, the tool tiles and the popover's cards. */
export const STAGGER = { chips: 0.28, tiles: 0.22, cards: 0.12 };

export default {
  duration: 28.6,
  bpm: 120,
  shots,
  at,
  hits: [
    { t: at("hero", "icon"), kind: "pop" },
    ...[0, 1, 2, 3].map((i) => ({ t: Math.round((at("hero", "chips") + i * STAGGER.chips) * 1000) / 1000, kind: "tap" })),
    { t: 4.0, kind: "line" },
    { t: at("notify", "callout"), kind: "open" },
    { t: at("notify", "tick"), kind: "tick" },
    { t: at("notify", "banner"), kind: "banner" },
    { t: 8.4, kind: "line" },
    ...[0, 1, 2, 3].map((i) => ({ t: Math.round((at("tools", "tiles") + i * STAGGER.tiles) * 1000) / 1000, kind: "pop" })),
    { t: 12.0, kind: "line" },
    { t: at("day", "open"), kind: "open" },
    { t: at("leave", "leave"), kind: "arrive" },
    { t: 20.6, kind: "whoosh" },
    { t: at("transcribe", "banner"), kind: "banner" },
    { t: at("transcribe", "lock"), kind: "tap" },
    { t: 24.8, kind: "line" },
    { t: 25.06, kind: "logo" },
  ],
  stills: [3.4, 7.6, 11.4, 15.8, 20.2, 24.2],
};
