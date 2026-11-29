// The Meeting Notifier launch clip. One scene drawn at any time t from the cues and the
// fixtures, in any of the three frames (16:9, 1:1, 9:16). The app's UI (menu bar status item,
// the reminder banner, the popover, the transcription banner) is rebuilt in HTML from the
// app's SwiftUI layout (Views/CalendarDropdownView.swift, TranscriptionBannerView) and shown
// flat: Meeting Notifier is a simple utility, so the motion comes from the interface and the
// type, not from a camera.
//
// Change the words in cues.mjs, the meetings in fixtures.mjs and colors in brand.json. Never
// edit a rendered frame.

import { endCard } from "/_reel/runtime/endcard.mjs";
import { brandText, clamp, ease, escape, fillBrand, frame, grain, setValue, start, valueAt } from "/_reel/runtime/reel.mjs";

import CUES, { STAGGER } from "./cues.mjs";
import { CLOCK, MEETINGS, RECORDING, REMINDER, STATUS, TOOLS } from "./fixtures.mjs";

const { root, w, name: format } = frame();
root.dataset.format = format;
const shot = (id) => CUES.shots.find((s) => s.id === id);
const at = CUES.at;

/** Scale of the scene groups and of the popover, per frame shape. */
const LAYOUT = { "16x9": { group: 1, pop: 0.85 }, "1x1": { group: 0.9, pop: 0.72 }, "9x16": { group: 1.1, pop: 1.15 } }[format];

const TICK = at("notify", "tick");
const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
const REC0 = shot("transcribe").start;
const STEPS = {
  status: [[0, STATUS.before], [TICK, STATUS.after]],
  clock: [[0, CLOCK.before], [TICK, CLOCK.after]],
  // The recording timer counts up once a second through the transcription shot.
  elapsed: [[0, `${RECORDING.service} · ${mmss(RECORDING.elapsed)}`], ...Array.from({ length: 5 }, (_, i) => [REC0 + i + 1, `${RECORDING.service} · ${mmss(RECORDING.elapsed + i + 1)}`])],
};

// ---- markup -----------------------------------------------------------------------------

const ICON = `<img class="mt-appicon" data-brand-src="logos.appIcon" alt="">`;
const LOGO = (id) => (id === "webex" ? "/launch/assets/webex.svg" : `/launch/assets/${id}.png`);
const svg = (d, box = 20) => `<svg viewBox="0 0 ${box} ${box}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
const G = {
  clock: svg('<circle cx="10" cy="10" r="7.5"/><path d="M10 5.5V10l3 2"/>'),
  video: svg('<rect x="2" y="5" width="11" height="10" rx="2.5" fill="currentColor"/><path d="M13 9l5-3v8l-5-3z" fill="currentColor"/>'),
  people: svg('<circle cx="7.5" cy="7" r="3" fill="currentColor"/><circle cx="14" cy="7.5" r="2.4" fill="currentColor"/><path d="M2.5 17c0-3 2.2-5 5-5s5 2 5 5M13 12c2.6 0 4.5 1.8 4.5 4.5"/>'),
  pin: svg('<path d="M10 18s-5.5-5.3-5.5-9.5a5.5 5.5 0 0 1 11 0C15.5 12.7 10 18 10 18z"/><circle cx="10" cy="8.5" r="2"/>'),
  car: svg('<path d="M3 14V10.5l2-4.5h10l2 4.5V14z" fill="currentColor"/><circle cx="6.5" cy="15" r="1.6" fill="currentColor"/><circle cx="13.5" cy="15" r="1.6" fill="currentColor"/>'),
  lock: svg('<rect x="4" y="9" width="12" height="9" rx="2" fill="currentColor"/><path d="M6.5 9V6.5a3.5 3.5 0 0 1 7 0V9"/>'),
  pause: svg('<path d="M7 4v12M13 4v12" stroke-width="3"/>'),
  stop: svg('<rect x="4.5" y="4.5" width="11" height="11" rx="2" fill="currentColor" stroke="none"/>'),
  refresh: svg('<path d="M16 10a6 6 0 1 1-2-4.5M16 3v3h-3"/>'),
  window: svg('<rect x="3" y="4" width="14" height="12" rx="2"/><path d="M3 8h14"/>'),
  gear: svg('<circle cx="10" cy="10" r="2.6"/><path d="M10 2.5v2.2M10 15.3v2.2M2.5 10h2.2M15.3 10h2.2M4.7 4.7l1.6 1.6M13.7 13.7l1.6 1.6M4.7 15.3l1.6-1.6M13.7 6.3l1.6-1.6"/>'),
  wave: svg('<path d="M4 8v4M7.5 5v10M11 7v6M14.5 4v12M18 8v4"/>'),
  calendar: svg('<rect x="3" y="4.5" width="14" height="12.5" rx="2"/><path d="M3 8.5h14M7 2.5v4M13 2.5v4"/>'),
  power: svg('<path d="M6 5.5a6.5 6.5 0 1 0 8 0M10 2.5v7"/>'),
};

/** A caption as one span per word, so words can sharpen in one after another. */
function words(text, cls = "w") {
  let accent = false;
  return brandText(text)
    .split(" ")
    .map((word) => {
      if (word.startsWith("*")) accent = true;
      const html = `<span class="${cls}${accent ? " a" : ""}">${escape(word.replace(/\*/g, ""))}</span>`;
      if (word.endsWith("*") || word.endsWith("*.")) accent = false;
      return html;
    })
    .join(" ");
}

const card = (m) => `
  <div class="mt-card" data-card="${m.id}"><i style="background:${m.color}"></i>
    <div class="mt-card-in">
      <div class="mt-card-top">${m.soon ? `<span class="mt-soon">${m.soon}</span>` : ""}<span>${escape(m.range)}</span>
        ${m.service ? `<span class="mt-join">${m.service === "teams" ? G.people : G.video}Join</span>` : ""}</div>
      <div class="mt-card-title">${escape(m.title)}</div>
      <div class="mt-meta"><i style="background:${m.color}"></i>${escape(m.calendar)} · ${m.attendees} attendees</div>
      ${m.location ? `<div class="mt-loc">${G.pin}${escape(m.location)}</div>` : ""}
      ${m.leave ? `<div class="mt-depart"><div class="mt-depart-in"><i class="mt-halo"></i>${G.car}${escape(m.leave)}</div></div>` : ""}
    </div>
  </div>`;

root.innerHTML = `
  <div class="mt-bg"><i class="mt-blob b1"></i><i class="mt-blob b2"></i></div>
  <div class="mt-mark">${ICON}<b data-brand="name"></b></div>
  ${CUES.shots
    .filter((s) => s.caption)
    .map((s) => `<div class="mt-cap${s.low ? " low" : ""}" data-shot="${s.id}">${words(s.caption)}${s.sub ? `<span class="mt-sub">${words(s.sub, "w s")}</span>` : ""}</div>`)
    .join("")}
  <div class="mt-group mt-hero" data-shot="hero">
    <i class="mt-heroglow"></i>
    <img class="mt-bigicon" data-brand-src="logos.appIcon" alt="">
    <div class="mt-chips">${MEETINGS.slice(0, 4).map((m) => `<div class="mt-chip"><i style="background:${m.color}"></i><b>${m.time12}</b>${escape(m.title)}</div>`).join("")}</div>
  </div>
  <div class="mt-group mt-notify" data-shot="notify">
    <div class="mt-callout"><img src="${LOGO(STATUS.service)}" alt=""><span class="v-status"></span></div>
    <div class="mt-banner">${ICON}<div class="mt-banner-text"><div class="mt-banner-top">${escape(REMINDER.title)}<span>now</span></div><div class="mt-banner-body">${escape(REMINDER.body)}</div></div></div>
  </div>
  <div class="mt-group mt-tools" data-shot="tools">
    ${TOOLS.map((x) => `<div class="mt-tool"><div class="mt-tile"><img src="${LOGO(x.id)}" alt=""></div><span>${escape(x.label)}</span></div>`).join("")}
  </div>
  <div class="mt-group mt-rec" data-shot="transcribe">
    <div class="mt-recbanner"><div class="mt-recdot"><i></i></div><div class="mt-rectext"><b>${escape(RECORDING.title)}</b><span class="v-elapsed"></span></div>
      <div class="mt-recbtn">${G.pause}</div><div class="mt-recbtn" style="color:var(--ui-destructive)">${G.stop}</div></div>
    <div class="mt-wave">${Array.from({ length: 41 }, () => "<i></i>").join("")}</div>
    <div class="mt-lock">${G.lock}Transcribed on your Mac</div>
  </div>
  <div class="mt-menubar">
    <i class="mt-apple" style="background:currentColor;-webkit-mask:url(/launch/assets/apple.svg) center/contain no-repeat"></i>
    <b>Finder</b><span>File</span><span>Edit</span><span>View</span><span>Go</span><span>Window</span><span>Help</span>
    <div class="mt-menubar-right">
      <div class="mt-item"><img src="${LOGO(STATUS.service)}" alt=""><span class="mt-status v-status"></span></div>
      <span class="mt-day">${CLOCK.day}</span><span class="mt-clock v-clock"></span>
    </div>
  </div>
  <div class="mt-popover">
    <div class="mt-pop-head"><b data-brand="name"></b><span class="mt-pill">${G.clock}IN 15 MIN</span></div>
    <div class="mt-pop-body">
      <div class="mt-section"><b>Today · ${CLOCK.day}</b><span>${CLOCK.updated}</span></div>
      ${MEETINGS.map(card).join("")}
    </div>
    <div class="mt-pop-foot">${G.refresh}${G.window}${G.gear}${G.wave}${G.calendar}<span style="flex:1"></span>${G.power}</div>
  </div>`;
fillBrand(root);

const $ = (sel) => root.querySelector(sel);
const $$ = (sel) => [...root.querySelectorAll(sel)];
const card4 = endCard(root, { line: "lines.cta", duration: shot("end").end - shot("end").start });
const grainAt = grain(root);
const popover = $(".mt-popover");
const bars = $$(".mt-wave i");
// Bars run from the accent at the edges to the theme's red in the middle, like a level meter.
bars.forEach((b, i) => (b.style.background = `color-mix(in srgb, var(--ui-primary) ${Math.round(70 * (1 - Math.abs(i - 20) / 20))}%, var(--brand-accent))`));

// Fixed geometry, measured on the first frame: the popover hangs under the status item.
let measured = false;
function measure() {
  const item = $(".mt-item").getBoundingClientRect();
  popover.style.right = `${Math.round(Math.min(w - item.right - 6, w - 40 - 760 * LAYOUT.pop))}px`;
  const depart = $(".mt-depart");
  depart.dataset.h = depart.firstElementChild.offsetHeight + 16; // offsetHeight ignores the popover's scale
  measured = true;
}

// ---- motion -------------------------------------------------------------------------------

/** Opacity, blur and rise for something that sharpens in `since` seconds after it starts. */
function sharpen(el, since, { rise = 18, dur = 0.55, blur = 10, x = 0 } = {}) {
  const p = ease.outQuint(clamp(since / dur));
  el.style.opacity = since < 0 ? "0" : p.toFixed(4);
  el.style.filter = p >= 1 ? "none" : `blur(${(blur * (1 - p)).toFixed(3)}px)`;
  el.style.transform = `translate(${(x * (1 - p)).toFixed(2)}px, ${(rise * (1 - p)).toFixed(2)}px)`;
}

/** A spring overshoot that settles: 0 at rest, about 0.12 at its peak. */
const bounce = (since) => (since < 0 ? 0 : Math.exp(-since * 6) * Math.sin(since * 14) * 0.12);

/** How far a shot has gone out: 0 until its last 0.25 s, then up to 1 at its end. */
const leaving = (s, t) => clamp((t - (s.end - 0.25)) / 0.25);

function captions(t) {
  for (const el of $$(".mt-cap")) {
    const s = shot(el.dataset.shot);
    const show = t >= s.start && t < s.end;
    el.style.display = show ? "block" : "none";
    if (!show) continue;
    const out = leaving(s, t);
    el.style.opacity = (1 - out).toFixed(4);
    el.style.filter = out > 0 ? `blur(${(8 * out).toFixed(3)}px)` : "none";
    const main = [...el.querySelectorAll(".w:not(.s)")];
    main.forEach((word, i) => sharpen(word, t - s.start - 0.08 - i * 0.045, { rise: 26, dur: 0.5 }));
    const subAt = s.events?.sub ?? 0.25 + main.length * 0.045;
    el.querySelectorAll(".w.s").forEach((word, i) => sharpen(word, t - s.start - subAt - i * 0.03, { rise: 14, dur: 0.5 }));
  }
}

/** Shows a scene group in its shot with a slow push, and blurs it out as the shot ends. */
function group(el, t) {
  const s = shot(el.dataset.shot);
  const show = t >= s.start && t < s.end;
  el.style.display = show ? "flex" : "none";
  if (!show) return null;
  const out = leaving(s, t);
  el.style.opacity = (1 - out).toFixed(4);
  el.style.filter = out > 0 ? `blur(${(10 * out).toFixed(3)}px)` : "none";
  el.style.transform = `scale(${(LAYOUT.group * (1 + 0.03 * clamp((t - s.start) / (s.end - s.start)))).toFixed(5)})`;
  return t - s.start;
}

function hero(t) {
  if (group($(".mt-hero"), t) == null) return;
  const since = t - at("hero", "icon");
  const icon = $(".mt-bigicon");
  icon.style.opacity = since < 0 ? "0" : clamp(since / 0.15).toFixed(4);
  icon.style.transform = `scale(${since < 0 ? 0.6 : (0.6 + 0.4 * ease.outQuint(clamp(since / 0.45)) + bounce(since) * 1.4).toFixed(4)}) rotate(${(-6 * (1 - ease.outQuint(clamp(since / 0.6)))).toFixed(3)}deg)`;
  $(".mt-heroglow").style.opacity = (0.9 * ease.outQuint(clamp(since / 0.8)) * (0.85 + 0.15 * Math.sin(t * 1.6))).toFixed(4);
  $$(".mt-chip").forEach((c, i) => sharpen(c, t - at("hero", "chips") - i * STAGGER.chips, { rise: 0, x: format === "16x9" ? 70 : 0, dur: 0.6 }));
}

function notify(t) {
  if (group($(".mt-notify"), t) == null) return;
  const c = t - at("notify", "callout");
  const callout = $(".mt-callout");
  callout.style.opacity = c < 0 ? "0" : clamp(c / 0.15).toFixed(4);
  callout.style.transform = `translateY(${(-160 * (1 - ease.outQuint(clamp(c / 0.5)))).toFixed(2)}px) scale(${c < 0 ? 0.45 : (0.45 + 0.55 * ease.outQuint(clamp(c / 0.5)) + bounce(c)).toFixed(4)})`;
  // The banner springs in from the right edge, the way a real notification arrives.
  const b = t - at("notify", "banner");
  const banner = $(".mt-banner");
  banner.style.opacity = b < 0 ? "0" : clamp(b / 0.15).toFixed(4);
  banner.style.transform = `translateX(${((1 - ease.outQuint(clamp(b / 0.55))) * 600 - bounce(b) * 160).toFixed(2)}px)`;
  banner.querySelector(".mt-appicon").style.transform = `scale(${(1 + bounce(b - 0.3) * 1.6).toFixed(4)})`;
}

function tools(t) {
  if (group($(".mt-tools"), t) == null) return;
  $$(".mt-tool").forEach((el, i) => {
    const since = t - at("tools", "tiles") - i * STAGGER.tiles;
    const tile = el.querySelector(".mt-tile");
    tile.style.opacity = since < 0 ? "0" : clamp(since / 0.12).toFixed(4);
    tile.style.transform = `scale(${since < 0 ? 0.5 : (0.5 + 0.5 * ease.outQuint(clamp(since / 0.4)) + bounce(since) * 1.5).toFixed(4)})`;
    sharpen(el.querySelector("span"), since - 0.2, { rise: 12, dur: 0.45 });
  });
}

function transcribe(t) {
  const local = group($(".mt-rec"), t);
  if (local == null) return;
  const waveP = ease.outQuint(clamp((t - at("transcribe", "wave")) / 0.9));
  bars.forEach((b, i) => {
    const u = (i - 20) / 20;
    const env = Math.exp(-((u * 1.55) ** 2));
    const live = 0.55 + 0.45 * Math.sin(i * 1.7 + t * 6.1) * Math.sin(i * 0.53 + t * 3.7 + 1.1);
    b.style.height = `${Math.max(12, (0.08 + 0.92 * env * (0.35 + 0.65 * Math.abs(live))) * 330 * waveP).toFixed(2)}px`;
  });
  sharpen($(".mt-recbanner"), t - at("transcribe", "banner"), { rise: -30, dur: 0.6 });
  sharpen($(".mt-lock"), t - at("transcribe", "lock"), { rise: 20, dur: 0.6 });
  $(".mt-recdot i").style.opacity = (0.65 + 0.35 * Math.sin(t * 4.5)).toFixed(4);
}

function menubar(t) {
  const enter = ease.outQuint(clamp((t - shot("notify").start) / 0.45));
  const exit = ease.inOutCubic(clamp((t - shot("transcribe").start) / 0.4));
  const show = t >= shot("notify").start && exit < 1;
  const bar = $(".mt-menubar");
  bar.style.display = show ? "flex" : "none";
  bar.style.transform = `translateY(${(-64 * (1 - enter + exit)).toFixed(2)}px)`;
  $(".mt-mark").style.opacity = show ? Math.max(1 - enter, exit).toFixed(4) : "1";
  // The status item lights up while the popover is open, and flashes when the countdown ticks.
  const open = clamp((t - at("day", "open") + 0.1) / 0.15) * (1 - clamp((t - shot("leave").end + 0.3) / 0.3));
  const flash = Math.max(0, 1 - Math.abs(t - TICK - 0.1) / 0.35);
  $(".mt-item").style.background = `color-mix(in srgb, var(--brand-on-deep) ${(Math.max(open * 22, flash * 26)).toFixed(2)}%, transparent)`;
}

function popoverAt(t) {
  const since = t - at("day", "open");
  const end = shot("leave").end;
  const show = since >= 0 && t < end;
  popover.style.display = show ? "flex" : "none";
  if (!show) return;
  const p = ease.outQuint(clamp(since / 0.35));
  const out = clamp((t - (end - 0.3)) / 0.3);
  popover.style.opacity = (p * (1 - out)).toFixed(4);
  popover.style.filter = out > 0 ? `blur(${(10 * out).toFixed(3)}px)` : "none";
  popover.style.clipPath = `inset(0 0 ${((1 - ease.outQuint(clamp(since / 0.5))) * 100).toFixed(3)}% 0 round 24px)`;
  popover.style.transform = `translateY(${(-12 * (1 - p)).toFixed(2)}px) scale(${(LAYOUT.pop * (0.96 + 0.04 * p)).toFixed(4)})`;
  // The cards fall into place one after another as the popover opens.
  $$(".mt-card").forEach((c, i) => sharpen(c, t - at("day", "cards") - i * STAGGER.cards, { rise: 24, dur: 0.5, blur: 6 }));
  // Leave on time: the other meetings dim, and the lunch card's departure line opens up.
  const focus = ease.inOutCubic(clamp((t - at("leave", "focus")) / 0.5));
  for (const c of $$(".mt-card")) {
    if (c.dataset.card === "lunch") c.style.borderColor = `color-mix(in srgb, var(--brand-accent) ${(55 * focus).toFixed(2)}%, var(--ui-border))`;
    else c.style.opacity = (Number(c.style.opacity) * (1 - 0.6 * focus)).toFixed(4);
  }
  const l = t - at("leave", "leave");
  const depart = $(".mt-depart");
  depart.style.height = `${(Number(depart.dataset.h) * ease.inOutCubic(clamp(l / 0.45))).toFixed(2)}px`;
  sharpen(depart.firstElementChild, l - 0.15, { rise: 10, dur: 0.5 });
  $(".mt-halo").style.opacity = (l < 0 ? 0 : 0.9 * ease.outQuint(clamp((l - 0.4) / 0.4)) * (0.75 + 0.25 * Math.cos((l - 0.4) * 3))).toFixed(4);
}

/** The background glow drifts slowly the whole time, so no frame is ever static. */
function background(t) {
  $(".b1").style.transform = `translate(${(160 * Math.sin(t * 0.23)).toFixed(2)}px, ${(90 * Math.cos(t * 0.19)).toFixed(2)}px)`;
  $(".b2").style.transform = `translate(${(-140 * Math.cos(t * 0.17)).toFixed(2)}px, ${(110 * Math.sin(t * 0.21)).toFixed(2)}px)`;
}

function frameAt(t) {
  if (!measured) measure();
  for (const [key, steps] of Object.entries(STEPS)) setValue($$(`.v-${key}`), valueAt(steps, t));
  background(t);
  captions(t);
  hero(t);
  notify(t);
  tools(t);
  transcribe(t);
  menubar(t);
  popoverAt(t);
  card4(t - shot("end").start);
  grainAt(t);
}

start({ duration: CUES.duration, frameAt });
