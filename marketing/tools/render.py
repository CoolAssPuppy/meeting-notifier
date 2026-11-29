#!/usr/bin/env python3
"""Render Meeting Notifier's Mac App Store screenshots and app preview.

Same approach as Mail Notifier's set: everything is drawn with Pillow on the
shared navy gradient and encoded with ffmpeg. The UI is illustrated from the
app's own layout code (CalendarDropdownView, ClassicMenuBuilder,
TranscriptionBannerView) and the default Cylon theme, with scripted sample
meetings. It is not a screen capture.

Run from the repository root:

    uv run --no-project --with pillow --with numpy python marketing/tools/render.py all

Targets: stills (six 2560 x 1600 PNGs), video (1920 x 1080, 30 fps), all.

Files go to "Reel Renders/Meeting Notifier/App Store" in Google Drive when Google Drive
for desktop is signed in, else ~/Downloads/Reel Renders/Meeting Notifier/App Store, never
into git. REEL_OUT picks another folder (the App Store files go in its "App Store" subfolder).
"""

from __future__ import annotations

import functools
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "marketing" / "tools"


def out_dir() -> Path:
    """Reel Renders/<app>/App Store, the same place reel puts the app's renders."""
    if os.environ.get("REEL_OUT"):
        return Path(os.environ["REEL_OUT"]).expanduser() / "App Store"
    cloud = Path.home() / "Library" / "CloudStorage"
    drives = sorted(d for d in cloud.glob("GoogleDrive-*") if (d / "My Drive").is_dir()) if cloud.is_dir() else []
    base = drives[0] / "My Drive" if drives else Path.home() / "Downloads"
    return base / "Reel Renders" / "Meeting Notifier" / "App Store"


OUT = out_dir()
RES = ROOT / "MeetingNotifier" / "MeetingNotifier" / "Resources"
ICON_PATH = ROOT / "MeetingNotifier/MeetingNotifier/Assets.xcassets/AppIcon.appiconset/icon_512x512@2x.png"

FONT_DIR = Path("/usr/share/fonts/truetype/freefont")
SS = 2  # supersampling for components

WHITE = (246, 247, 255)
SUB = (184, 190, 226)
FPS = 30

# Cylon theme (ThemeStore.swift), the app's default palette.
CY = dict(
    background=(0x0A, 0x0A, 0x0A), surface=(0x13, 0x13, 0x13), card=(0x1C, 0x1C, 0x1C),
    cardElevated=(0x26, 0x26, 0x26), cardInset=(0x11, 0x11, 0x11), border=(0x2B, 0x2B, 0x2B),
    borderStrong=(0x3A, 0x3A, 0x3A), divider=(0x22, 0x22, 0x22), foreground=(0xF5, 0xF5, 0xF5),
    foregroundSoft=(0xD4, 0xD4, 0xD4), muted=(0xA1, 0xA1, 0xA1), tertiary=(0x78, 0x78, 0x78),
    primary=(0xEF, 0x44, 0x44), success=(0x34, 0xD3, 0x99), warning=(0xFB, 0xBF, 0x24),
    destructive=(0xF8, 0x71, 0x71),
)

# Scripted sample day on Monday, December 14.
MEETINGS = [
    dict(time12="10:00 AM", end12="10:30 AM", time24="10:00 – 10:30", title="Design review",
         cal="Work", people=6, plat="zoom", color=(0x3B, 0x82, 0xF6), soon="IN 15 MIN"),
    dict(time12="11:30 AM", end12="12:00 PM", time24="11:30 – 12:00", title="Weekly sync with Priya",
         cal="Work", people=4, plat="meet", color=(0x3B, 0x82, 0xF6)),
    dict(time12="1:00 PM", end12="2:00 PM", time24="13:00 – 14:00", title="Lunch with Maya",
         cal="Personal", people=2, plat=None, color=(0x22, 0xC5, 0x5E),
         loc="Tartine Manufactory, 595 Alabama St", leave="Leave at 12:32 PM to arrive in time"),
    dict(time12="3:00 PM", end12="3:45 PM", time24="15:00 – 15:45", title="Customer call: Acme Corp",
         cal="Sales", people=8, plat="teams", color=(0xA8, 0x55, 0xF7)),
    dict(time12="4:30 PM", end12="5:00 PM", time24="16:30 – 17:00", title="Company all-hands",
         cal="Work", people=120, plat="webex", color=(0x3B, 0x82, 0xF6)),
]
# Story time is 9:45 AM, 15 minutes before Design review. The status item shows the
# next meeting's service icon, its name, and the countdown, as AppDelegate+MenuBar does.
CLOCK = "Mon Dec 14  9:45 AM"
STATUS_TITLE = "Design review (in 15m)"

CAPTIONS = {
    "hero": ("Meeting Notifier keeps you prepared for meetings and organizes your daily life.", None),
    "notify": ("Get notified of upcoming meetings.", None),
    "tools": ("Works great with your meeting tools.", "Just one click to start your meeting!"),
    "day": ("See your day at a glance.", None),
    "leave": ("Know when to leave for meetings across town.", None),
    "transcribe": ("Transcribe your online meetings.", "Safe and secure using your on-device AI models."),
}


# ---------------------------------------------------------------- helpers

@functools.lru_cache(maxsize=None)
def font(size: float, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "FreeSansBold.ttf" if bold else "FreeSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), max(1, round(size)))


def ease_out(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_back(x: float) -> float:
    x = min(1.0, max(0.0, x))
    c1, c3 = 1.4, 2.4
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def ease_io(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return 3 * x * x - 2 * x * x * x


def prog(t: float, start: float, dur: float) -> float:
    return min(1.0, max(0.0, (t - start) / dur))


def rgba(c, a=255):
    return (c[0], c[1], c[2], a)


@functools.lru_cache(maxsize=None)
def logo(name: str, px: int) -> Image.Image:
    if name == "webex":
        out = Path("/tmp") / f"mn-webex-{px}.png"
        if not out.exists():
            subprocess.run(["magick", "-background", "none", "-density", "2400",
                            str(TOOLS / "webex-mark.svg"), "-resize", f"{px}x{px}",
                            f"PNG32:{out}"], check=True)
        mask = Image.open(out).convert("RGBA").getchannel("A")
        yy, xx = np.mgrid[0:mask.height, 0:mask.width].astype(np.float32)
        u = ((xx / mask.width + yy / mask.height) / 2)[..., None]
        a, b = np.array([0x1D, 0x6C, 0xFF], np.float32), np.array([0x00, 0xC9, 0xA7], np.float32)
        img = Image.fromarray((a + (b - a) * u).astype(np.uint8), "RGB").convert("RGBA")
        img.putalpha(mask)
    elif name == "icon":
        img = Image.open(ICON_PATH).convert("RGBA")
    else:
        img = Image.open(RES / f"{name}.png").convert("RGBA")
    img.thumbnail((px, px), Image.LANCZOS)
    return img


@functools.lru_cache(maxsize=None)
def badge(height: int) -> Image.Image:
    out = Path("/tmp") / f"mn-badge-{height}.png"
    if not out.exists():
        subprocess.run(["magick", "-background", "none", "-density", "1200",
                        str(TOOLS / "mac-app-store-badge.svg"), "-resize", f"x{height}",
                        f"PNG32:{out}"], check=True)
    return Image.open(out).convert("RGBA")


class Sketch:
    """An RGBA layer drawn in logical units, supersampled, then downscaled."""

    def __init__(self, w: float, h: float, z: float):
        self.w, self.h, self.z = w, h, z
        self.k = z * SS
        self.img = Image.new("RGBA", (round(w * self.k), round(h * self.k)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def p(self, v: float) -> int:
        return round(v * self.k)

    def box(self, x, y, w, h):
        return [self.p(x), self.p(y), self.p(x + w) - 1, self.p(y + h) - 1]

    def rect(self, x, y, w, h, r=0, fill=None, outline=None, width=1.0):
        self.d.rounded_rectangle(self.box(x, y, w, h), radius=self.p(r), fill=fill,
                                 outline=outline, width=max(1, self.p(width)) if outline else 0)

    def circle(self, cx, cy, r, fill=None, outline=None, width=1.0):
        self.d.ellipse(self.box(cx - r, cy - r, 2 * r, 2 * r), fill=fill, outline=outline,
                       width=max(1, self.p(width)) if outline else 0)

    def line(self, pts, fill, width=1.0):
        self.d.line([(self.p(x), self.p(y)) for x, y in pts], fill=fill, width=max(1, self.p(width)),
                    joint="curve")

    def poly(self, pts, fill):
        self.d.polygon([(self.p(x), self.p(y)) for x, y in pts], fill=fill)

    def arc(self, cx, cy, r, a0, a1, fill, width=1.0):
        self.d.arc(self.box(cx - r, cy - r, 2 * r, 2 * r), a0, a1, fill=fill, width=max(1, self.p(width)))

    def text(self, x, y, s, size, bold=False, fill=WHITE, anchor="la", tracking=0.0):
        f = font(size * self.k, bold)
        if not tracking:
            self.d.text((self.p(x), self.p(y)), s, font=f, fill=fill, anchor=anchor)
            return
        w = self.text_w(s, size, bold, tracking)
        cx = x - (w if anchor[0] == "r" else w / 2 if anchor[0] == "m" else 0)
        for ch in s:
            self.d.text((self.p(cx), self.p(y)), ch, font=f, fill=fill, anchor="l" + anchor[1])
            cx += f.getlength(ch) / self.k + tracking

    def text_w(self, s, size, bold=False, tracking=0.0):
        f = font(size * self.k, bold)
        return f.getlength(s) / self.k + tracking * len(s)

    def paste(self, img: Image.Image, x, y, w, h):
        im = img.resize((self.p(w), self.p(h)), Image.LANCZOS)
        self.img.alpha_composite(im, (self.p(x), self.p(y)))

    def done(self) -> Image.Image:
        return self.img.resize((round(self.w * self.z), round(self.h * self.z)), Image.LANCZOS)


def glyph(sk: Sketch, name: str, cx: float, cy: float, s: float, c, w: float | None = None):
    """Simple stand-ins for the SF Symbols the app uses."""
    w = w or max(1.0, s * 0.11)
    h = s / 2
    if name == "clock":
        sk.circle(cx, cy, h * 0.9, outline=c, width=w)
        sk.line([(cx, cy - h * 0.5), (cx, cy), (cx + h * 0.4, cy + h * 0.2)], c, w)
    elif name == "video":
        sk.rect(cx - h, cy - h * 0.55, s * 0.68, s * 0.56, r=s * 0.12, fill=c)
        sk.poly([(cx + h * 0.32, cy - h * 0.05), (cx + h, cy - h * 0.5), (cx + h, cy + h * 0.5),
                 (cx + h * 0.32, cy + h * 0.05)], c)
    elif name == "pin":
        sk.circle(cx, cy - h * 0.25, h * 0.55, fill=c)
        sk.poly([(cx - h * 0.45, cy - h * 0.05), (cx + h * 0.45, cy - h * 0.05), (cx, cy + h * 0.95)], c)
        sk.circle(cx, cy - h * 0.25, h * 0.22, fill=(0, 0, 0, 0))
    elif name == "refresh":
        sk.arc(cx, cy, h * 0.8, 20, 300, c, w)
        a = math.radians(20)
        ex, ey = cx + h * 0.8 * math.cos(a), cy + h * 0.8 * math.sin(a)
        sk.poly([(ex - h * 0.4, ey - h * 0.1), (ex + h * 0.35, ey - h * 0.2), (ex + h * 0.05, ey + h * 0.45)], c)
    elif name == "window":
        sk.rect(cx - h * 0.95, cy - h * 0.75, s * 0.95, s * 0.75, r=s * 0.12, outline=c, width=w)
        sk.line([(cx - h * 0.95, cy - h * 0.3), (cx + h * 0.95, cy - h * 0.3)], c, w)
    elif name == "gear":
        pts = []
        for i in range(32):
            a = math.pi * 2 * i / 32
            r = h * (0.95 if (i // 2) % 2 == 0 else 0.7)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        sk.poly(pts, c)
        sk.circle(cx, cy, h * 0.32, fill=(0, 0, 0, 0))
    elif name == "wave":
        for i, f in enumerate([0.35, 0.7, 1.0, 0.6, 0.3]):
            x = cx - h * 0.8 + i * h * 0.4
            sk.line([(x, cy - h * f * 0.85), (x, cy + h * f * 0.85)], c, w * 1.1)
    elif name == "calendar":
        sk.rect(cx - h * 0.9, cy - h * 0.7, s * 0.9, s * 0.82, r=s * 0.12, outline=c, width=w)
        sk.line([(cx - h * 0.9, cy - h * 0.25), (cx + h * 0.9, cy - h * 0.25)], c, w)
        sk.line([(cx - h * 0.4, cy - h * 0.95), (cx - h * 0.4, cy - h * 0.55)], c, w)
        sk.line([(cx + h * 0.4, cy - h * 0.95), (cx + h * 0.4, cy - h * 0.55)], c, w)
    elif name == "power":
        sk.arc(cx, cy + h * 0.05, h * 0.78, -55, 235, c, w)
        sk.line([(cx, cy - h * 0.95), (cx, cy - h * 0.05)], c, w)
    elif name == "car":
        sk.rect(cx - h * 0.95, cy - h * 0.15, s * 0.95, s * 0.38, r=s * 0.1, fill=c)
        sk.poly([(cx - h * 0.6, cy - h * 0.1), (cx - h * 0.4, cy - h * 0.65), (cx + h * 0.4, cy - h * 0.65),
                 (cx + h * 0.6, cy - h * 0.1)], c)
        sk.circle(cx - h * 0.5, cy + h * 0.6, h * 0.22, fill=c)
        sk.circle(cx + h * 0.5, cy + h * 0.6, h * 0.22, fill=c)
    elif name == "tray":
        sk.line([(cx - h * 0.9, cy), (cx - h * 0.9, cy + h * 0.65), (cx + h * 0.9, cy + h * 0.65),
                 (cx + h * 0.9, cy)], c, w)
        sk.line([(cx - h * 0.9, cy), (cx - h * 0.35, cy), (cx - h * 0.2, cy + h * 0.25),
                 (cx + h * 0.2, cy + h * 0.25), (cx + h * 0.35, cy), (cx + h * 0.9, cy)], c, w)
        sk.line([(cx - h * 0.6, cy - h * 0.6), (cx + h * 0.6, cy - h * 0.6)], c, w)
    elif name == "people":
        sk.circle(cx - h * 0.3, cy - h * 0.35, h * 0.3, fill=c)
        sk.circle(cx + h * 0.45, cy - h * 0.3, h * 0.24, fill=c)
        sk.arc(cx - h * 0.3, cy + h * 0.75, h * 0.6, 180, 360, c, w * 1.4)
        sk.arc(cx + h * 0.5, cy + h * 0.7, h * 0.45, 200, 360, c, w * 1.2)
    elif name == "chevron":
        sk.line([(cx - h * 0.25, cy - h * 0.5), (cx + h * 0.25, cy), (cx - h * 0.25, cy + h * 0.5)], c, w)
    elif name == "lock":
        sk.rect(cx - h * 0.7, cy - h * 0.1, s * 0.7, s * 0.55, r=s * 0.08, fill=c)
        sk.arc(cx, cy - h * 0.15, h * 0.42, 180, 360, c, w * 1.3)
        sk.line([(cx - h * 0.42, cy - h * 0.15), (cx - h * 0.42, cy)], c, w * 1.3)
        sk.line([(cx + h * 0.42, cy - h * 0.15), (cx + h * 0.42, cy)], c, w * 1.3)
    elif name == "pause":
        sk.rect(cx - h * 0.55, cy - h * 0.6, s * 0.18, s * 0.6, r=s * 0.04, fill=c)
        sk.rect(cx + h * 0.19, cy - h * 0.6, s * 0.18, s * 0.6, r=s * 0.04, fill=c)
    elif name == "stop":
        sk.rect(cx - h * 0.55, cy - h * 0.55, s * 0.55, s * 0.55, r=s * 0.08, fill=c)
    elif name == "dot":
        sk.circle(cx, cy, h * 0.5, fill=c)


_SHADOWS: dict = {}


def cached_shadow(key, make, blur, alpha=0.45, dy=0.0):
    """shadowed() memoized by a caller-supplied key, so video frames reuse blurs."""
    k = (key, blur, alpha, dy)
    if k not in _SHADOWS:
        _SHADOWS[k] = shadowed(make(), blur, alpha, dy)
    return _SHADOWS[k]


def shadowed(img: Image.Image, blur: float, alpha: float = 0.45, dy: float = 0.0) -> tuple[Image.Image, int]:
    """Return the image with a soft drop shadow and the padding added on each side."""
    pad = int(blur * 3)
    out = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    a = img.getchannel("A").point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 255))
    sh.putalpha(a)
    out.alpha_composite(sh, (pad, pad + int(dy)))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(img, (pad, pad))
    return out, pad


# ---------------------------------------------------------------- components

@functools.lru_cache(maxsize=None)
def notification(z: float, title: str, body: str) -> Image.Image:
    """A macOS notification banner as posted by NotificationManager."""
    sk = Sketch(372, 74, z)
    sk.rect(0, 0, 372, 74, r=20, fill=(238, 240, 245, 250))
    sk.paste(logo("icon", 256), 13, 15, 44, 44)
    sk.text(68, 17, title, 14.5, True, fill=(21, 27, 45))
    sk.text(68, 38, body, 14, False, fill=(40, 46, 66))
    sk.text(356, 17, "now", 12, False, fill=(120, 124, 140), anchor="ra")
    return sk.done()


def status_pill(sk: Sketch, x, y, text, color, clock=False, size=9.0):
    tw = sk.text_w(text, size, True, 0.4)
    w = tw + 14 + (13 if clock else 0)
    h = size + 9
    sk.rect(x, y, w, h, r=h / 2, fill=rgba(color, 38), outline=rgba(color, 90), width=0.8)
    tx = x + 7
    if clock:
        glyph(sk, "clock", tx + 4.5, y + h / 2, 9, rgba(color), 1.2)
        tx += 13
    sk.text(tx, y + h / 2, text, size, True, fill=rgba(color), anchor="lm", tracking=0.4)
    return w


def meeting_card(sk: Sketch, x, y, w, m, leave: float = 0.0) -> float:
    """leave > 0 adds the travel-time row to an in-person meeting, fading in with leave."""
    c = CY
    show_leave = leave > 0 and m.get("leave")
    h = 87 + (33 if m.get("loc") else 0) + (32 if show_leave else 0)
    sk.rect(x, y, w, h, r=10, fill=rgba(c["card"]), outline=rgba(c["border"]), width=1)
    sk.rect(x + 0.5, y + 8, 3, h - 16, r=1.5, fill=rgba(m["color"]))
    ix, iy = x + 15, y + 11
    px = ix
    if m.get("soon"):
        px += status_pill(sk, ix, iy + 1, m["soon"], c["warning"]) + 8
    sk.text(px, iy + 10, m["time24"], 10, False, fill=rgba(c["muted"]), anchor="lm")
    if m["plat"]:
        cw = 52
        cxp = x + w - 12 - cw
        sk.rect(cxp, iy, cw, 20, r=10, fill=rgba(c["cardElevated"]), outline=rgba(c["borderStrong"]), width=1)
        glyph(sk, "people" if m["plat"] == "teams" else "video", cxp + 14, iy + 10, 10, rgba(c["foreground"]))
        sk.text(cxp + 23, iy + 10, "Join", 10, True, fill=rgba(c["foreground"]), anchor="lm")
    sk.text(ix, iy + 27, m["title"], 14, True, fill=rgba(c["foreground"]))
    sk.circle(ix + 3, iy + 58, 3, fill=rgba(m["color"]))
    sk.text(ix + 12, iy + 58, f"{m['cal']} · {m['people']} attendees", 11, False,
            fill=rgba(c["muted"]), anchor="lm")
    if m.get("loc"):
        lw = sk.text_w(m["loc"], 11) + 36
        sk.rect(ix, iy + 72, lw, 26, r=8, fill=rgba(c["cardInset"]), outline=rgba(c["border"]), width=1)
        glyph(sk, "pin", ix + 14, iy + 85, 11, rgba(c["primary"]))
        sk.text(ix + 26, iy + 85, m["loc"], 11, False, fill=rgba(c["foregroundSoft"]), anchor="lm")
    if show_leave:
        wc = c["warning"]
        lw = sk.text_w(m["leave"], 11, True) + 38
        a = leave
        sk.rect(ix, iy + 104, lw, 26, r=8, fill=rgba(wc, int(38 * a)), outline=rgba(wc, int(150 * a)), width=1)
        glyph(sk, "car", ix + 15, iy + 116, 12, rgba(wc, int(255 * a)))
        sk.text(ix + 28, iy + 117, m["leave"], 11, True, fill=rgba(wc, int(255 * a)), anchor="lm")
    return h


@functools.lru_cache(maxsize=None)
def popover(z: float, leave: float = 0.0) -> Image.Image:
    """The pretty popover (CalendarDropdownView), 380 x 620 pt, Cylon theme."""
    c = CY
    W, H = 380, 620
    sk = Sketch(W, H, z)
    sk.rect(0, 0, W, H, r=12, fill=rgba(c["background"]))
    # header
    sk.rect(0, 0, W, 44, r=12, fill=rgba(c["surface"]))
    sk.rect(0, 30, W, 14, fill=rgba(c["surface"]))
    sk.text(14, 22, "Meeting Notifier", 13, True, fill=rgba(c["foreground"]), anchor="lm")
    pw = sk.text_w("IN 15 MIN", 9, True, 0.4) + 27
    status_pill(sk, W - 14 - pw, 13, "IN 15 MIN", c["warning"], clock=True)
    sk.rect(0, 44, W, 1, fill=rgba(c["divider"]))
    # body
    body = Sketch(W, H - 85, z)
    y = 14
    body.text(18, y + 6, "TODAY · MON DEC 14", 10, True, fill=rgba(c["tertiary"]), anchor="lm", tracking=0.6)
    body.text(W - 18, y + 6, "Updated 9:45", 10, False, fill=rgba(c["muted"]), anchor="rm")
    y += 20
    for m in MEETINGS:
        y += meeting_card(body, 12, y, W - 24, m, leave) + 8
    sk.img.alpha_composite(body.img, (0, sk.p(45)))
    # footer
    sk.rect(0, H - 40, W, 1, fill=rgba(c["divider"]))
    sk.rect(0, H - 39, W, 39, r=12, fill=rgba(c["surface"]))
    sk.rect(0, H - 39, W, 14, fill=rgba(c["surface"]))
    for i, g in enumerate(["refresh", "window", "gear", "wave", "calendar"]):
        glyph(sk, g, 26 + i * 34, H - 19.5, 14, rgba(c["foreground"]), 1.4)
    glyph(sk, "power", W - 26, H - 19.5, 14, rgba(c["foreground"]), 1.4)
    sk.rect(0.5, 0.5, W - 1, H - 1, r=12, outline=rgba(c["borderStrong"]), width=1)
    return sk.done()


@functools.lru_cache(maxsize=None)
def transcription_banner(z: float, elapsed: str, pulse_q: int) -> Image.Image:
    """TranscriptionBannerView while recording."""
    c = CY
    W, H = 330, 52
    sk = Sketch(W + 8, H + 8, z)
    pulse = pulse_q / 10
    sk.rect(1, 1, W + 6, H + 6, r=14, outline=rgba(c["destructive"], int(40 + 50 * pulse)), width=3)
    sk.rect(4, 4, W, H, r=12, fill=rgba(c["surface"], 245),
            outline=rgba(c["destructive"], int(120 + 120 * pulse)), width=1.5)
    sk.circle(4 + 26, 4 + 26, 14, fill=rgba(c["destructive"], 50))
    sk.circle(4 + 26, 4 + 26, 5.5, fill=rgba(c["destructive"]))
    sk.text(4 + 50, 4 + 19, "Design review", 12, True, fill=rgba(c["foreground"]), anchor="lm")
    sk.text(4 + 50, 4 + 35, f"Zoom · ● {elapsed}", 10, False, fill=rgba(c["muted"]), anchor="lm")
    for i, g in enumerate(["pause", "stop"]):
        bx = 4 + W - 70 + i * 32
        sk.rect(bx, 4 + 12, 28, 28, r=8, fill=rgba(c["cardElevated"]))
        glyph(sk, g, bx + 14, 4 + 26, 12, rgba(c["destructive"] if g == "stop" else c["foreground"]))
    return sk.done()


@functools.lru_cache(maxsize=None)
def chip(z: float, text: str, glyph_name: str, dot=None) -> Image.Image:
    tw = Sketch(1, 1, 1).text_w(text, 13, True)
    W = tw + 46
    sk = Sketch(W, 34, z)
    sk.rect(0, 0, W, 34, r=17, fill=(24, 26, 44, 235), outline=(255, 255, 255, 40), width=1)
    if dot:
        sk.circle(20, 17, 5, fill=rgba(dot))
    else:
        glyph(sk, glyph_name, 20, 17, 13, (255, 210, 90, 255), 1.5)
    sk.text(34, 17, text, 13, True, fill=(240, 241, 250, 255), anchor="lm")
    return sk.done()


@functools.lru_cache(maxsize=None)
def tool_tile(z: float, name: str) -> Image.Image:
    sk = Sketch(100, 100, z)
    sk.rect(0, 0, 100, 100, r=23, fill=(255, 255, 255, 255))
    lg = logo(name, 512)
    s = 58 if name != "teams" else 62
    ratio = lg.height / lg.width
    sk.paste(lg, 50 - s / 2, 50 - s * ratio / 2, s, s * ratio)
    return sk.done()


@functools.lru_cache(maxsize=None)
def cursor(z: float) -> Image.Image:
    sk = Sketch(20, 28, z)
    pts = [(1.5, 1.5), (1.5, 21), (6.2, 16.6), (9.4, 24.2), (12.6, 22.8), (9.5, 15.4), (16, 15.2)]
    sk.poly([(x - 1.2, y - 1.2) for x, y in pts], (0, 0, 0, 255))
    sk.line(pts + [pts[0]], (255, 255, 255, 255), 1.6)
    sk.poly([(x + 0.4, y + 0.6) for x, y in [(2.6, 4.2), (2.6, 18.4), (6.6, 14.6), (9.9, 22.2), (11.2, 21.6),
                                             (8.0, 14.1), (13.4, 14.0)]], (0, 0, 0, 255))
    return sk.done()


# ---------------------------------------------------------------- frame

class Frame:
    def __init__(self, W: int, H: int):
        self.W, self.H = W, H
        self.s = W / 1920
        self.Hd = H / self.s
        self.img = background(W, H).copy()

    def P(self, v: float) -> int:
        return round(v * self.s)

    def put(self, layer: Image.Image, x: float, y: float, alpha: float = 1.0, scale: float = 1.0,
            anchor: str = "lt"):
        if alpha <= 0.003:
            return
        if scale != 1.0:
            layer = layer.resize((max(1, round(layer.width * scale)), max(1, round(layer.height * scale))),
                                 Image.BICUBIC)
        px, py = self.P(x), self.P(y)
        if anchor[0] == "m":
            px -= layer.width // 2
        elif anchor[0] == "r":
            px -= layer.width
        if anchor[1] == "m":
            py -= layer.height // 2
        elif anchor[1] == "b":
            py -= layer.height
        if alpha < 1.0:
            layer = layer.copy()
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
        self.img.alpha_composite(layer, (px, py), (max(0, -px), max(0, -py))) if (px < 0 or py < 0) else \
            self.img.alpha_composite(layer, (px, py))

    def text_layer(self, lines, size, bold, fill):
        f = font(size * self.s, bold)
        lh = size * 1.12 * self.s
        w = max(int(f.getlength(l)) for l in lines) + 4
        h = int(lh * len(lines) + size * 0.4 * self.s)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i, l in enumerate(lines):
            d.text((0, i * lh), l, font=f, fill=fill)
        return im


@functools.lru_cache(maxsize=None)
def background(W: int, H: int) -> Image.Image:
    """Mail Notifier's navy radial gradient: (13+40v, 17+36v, 32+75v)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.70, H * 0.33
    d = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy) / (H * 1.15)) ** 2)
    v = np.clip(1 - d / 0.62, 0, 1) ** 1.35
    arr = np.stack([13 + 40 * v, 17 + 36 * v, 32 + 75 * v], -1)
    arr += np.random.default_rng(7).uniform(-0.6, 0.6, arr.shape)  # dither against banding
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    return img


def wrap(text: str, size: float, bold: bool, max_w: float) -> list[str]:
    f = font(size, bold)
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if f.getlength(trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


@functools.lru_cache(maxsize=None)
def caption_layers(key: str, s: float, max_w: float):
    head, sub = CAPTIONS[key]
    size = 76
    while True:
        lines = wrap(head, size, True, max_w)
        if len(lines) <= 4 or size <= 50:
            break
        size -= 2
    fr = Frame.__new__(Frame)
    fr.s = s
    hl = fr.text_layer(lines, size, True, WHITE)
    sl = fr.text_layer(wrap(sub, 36, False, max_w), 36, False, SUB) if sub else None
    return hl, sl, size


def draw_caption(fr: Frame, key: str, t: float, still: bool, max_w: float = 780, start: float = 0.15):
    hl, sl, size = caption_layers(key, fr.s, max_w)
    gap = 34
    total = hl.height / fr.s + ((sl.height / fr.s + gap) if sl else 0)
    y0 = fr.Hd / 2 - total / 2 + (30 if fr.Hd > 1100 else 20)
    a = 1.0 if still else ease_out(prog(t, start, 0.6))
    dy = 0 if still else (1 - a) * 24
    fr.put(hl, 94, y0 + dy, a)
    if sl:
        a2 = 1.0 if still else ease_out(prog(t, start + 0.35, 0.6))
        fr.put(sl, 94, y0 + hl.height / fr.s + gap + (1 - a2) * 18, a2)


def draw_brand(fr: Frame, alpha: float = 1.0, menubar: bool = False):
    y = 154 if fr.Hd > 1100 else 110
    s = fr.s
    icon = logo("icon", 256).resize((fr.P(52), fr.P(52)), Image.LANCZOS)
    fr.put(icon, 94, y - 26, alpha)
    lay = brand_text(s)
    fr.put(lay, 158, y, alpha, anchor="lm")


@functools.lru_cache(maxsize=None)
def brand_text(s):
    f = font(31 * s, True)
    im = Image.new("RGBA", (int(f.getlength("Meeting Notifier")) + 4, int(44 * s)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, im.height / 2), "Meeting Notifier", font=f, fill=WHITE, anchor="lm")
    return im


MENUBAR_H = 64
BAR_TXT = (240, 241, 250, 255)
BAR_FONT = 22
# System extras right of the status item, right to left after the clock: (glyph, width).
SYSTEM_ITEMS = [("control", 30), ("search", 26), ("wifi", 30), ("battery", 44)]


@functools.lru_cache(maxsize=None)
def mark(name: str, px: int, color: tuple) -> Image.Image:
    """A one-color Simple Icons mark from tools/<name>-mark.svg."""
    out = Path("/tmp") / f"mn-{name}-{px}.png"
    if not out.exists():
        subprocess.run(["magick", "-background", "none", "-density", "2400", str(TOOLS / f"{name}-mark.svg"),
                        "-resize", f"{px}x{px}", f"PNG32:{out}"], check=True)
    alpha = Image.open(out).convert("RGBA").getchannel("A")
    img = Image.new("RGBA", alpha.size, color)
    img.putalpha(alpha)
    return img


def bar_layout(clock: str, title: str) -> tuple[float, float]:
    """Left edge and width of the Meeting Notifier status item in design px."""
    m = Sketch(1, 1, 1)
    x = 1920 - 40 - m.text_w(clock, BAR_FONT) - 30
    for _, w in SYSTEM_ITEMS:
        x -= w + 26
    w = 26 + 10 + m.text_w(title, BAR_FONT)
    return x - 8 - w, w


def bar_glyph(sk: Sketch, name: str, x: float, w: float, c):
    cy = MENUBAR_H / 2
    if name == "battery":
        sk.rect(x, cy - 10, w - 5, 20, r=5.5, outline=c, width=1.8)
        sk.rect(x + 3.5, cy - 6.5, (w - 12) * 0.8, 13, r=3, fill=c)
        sk.rect(x + w - 3.5, cy - 4, 2.5, 8, r=1.2, fill=c)
    elif name == "wifi":
        cx, by = x + w / 2, cy + 9
        for r in (17, 11):
            sk.arc(cx, by, r, 225, 315, c, 2.6)
        sk.poly([(cx - 4.5, by - 4.5), (cx + 4.5, by - 4.5), (cx, by)], c)
    elif name == "search":
        sk.circle(x + 10, cy - 3, 8, outline=c, width=2.2)
        sk.line([(x + 15.5, cy + 2.5), (x + 22, cy + 9)], c, 2.6)
    elif name == "control":
        for dy in (-6, 6):
            sk.rect(x + 2, cy + dy - 4.5, w - 4, 9, r=4.5, outline=c, width=1.7)
        sk.circle(x + w - 8, cy - 6, 3, fill=c)
        sk.circle(x + 8, cy + 6, 3, fill=c)


@functools.lru_cache(maxsize=None)
def status_item(s: float, title: str) -> Image.Image:
    """Just the status item: service icon, meeting name, countdown."""
    m = Sketch(1, 1, 1)
    w = 26 + 10 + m.text_w(title, BAR_FONT)
    sk = Sketch(w, MENUBAR_H, s)
    sk.paste(logo("zoom", 256), 0, MENUBAR_H / 2 - 13, 26, 26)
    sk.text(36, MENUBAR_H / 2, title, BAR_FONT, False, fill=BAR_TXT, anchor="lm")
    return sk.done()


@functools.lru_cache(maxsize=None)
def menubar(s: float, clock: str, title: str, active: bool) -> Image.Image:
    """The macOS menu bar with Finder frontmost and Meeting Notifier's status item."""
    sk = Sketch(1920, MENUBAR_H, s)
    sk.rect(0, 0, 1920, MENUBAR_H, fill=(30, 33, 52, 235))
    sk.rect(0, MENUBAR_H - 1.2, 1920, 1.2, fill=(255, 255, 255, 30))
    sk.paste(mark("apple", 128, BAR_TXT), 40, MENUBAR_H / 2 - 14, 24, 28)
    x = 98
    for i, item in enumerate(["Finder", "File", "Edit", "View", "Go", "Window", "Help"]):
        sk.text(x, MENUBAR_H / 2, item, BAR_FONT, i == 0, fill=BAR_TXT, anchor="lm")
        x += sk.text_w(item, BAR_FONT, i == 0) + 24
    x = 1920 - 40
    sk.text(x, MENUBAR_H / 2, clock, BAR_FONT, False, fill=BAR_TXT, anchor="rm")
    x -= sk.text_w(clock, BAR_FONT) + 30
    for name, w in SYSTEM_ITEMS:
        x -= w
        bar_glyph(sk, name, x, w, BAR_TXT)
        x -= 26
    sx, w = bar_layout(clock, title)
    if active:
        sk.rect(sx - 10, 12, w + 20, MENUBAR_H - 24, r=9, fill=(255, 255, 255, 56))
    img = sk.done()
    img.alpha_composite(status_item(s, title), (round(sx * s), 0))
    return img


def status_item_x() -> float:
    return bar_layout(CLOCK, STATUS_TITLE)[0]


def status_item_center() -> float:
    sx, w = bar_layout(CLOCK, STATUS_TITLE)
    return sx + w / 2


def draw_menubar(fr: Frame, t: float, still: bool, active: bool, start: float = 0.0,
                 clock: str = CLOCK, title: str = STATUS_TITLE):
    a = 1.0 if still else ease_out(prog(t, start, 0.5))
    fr.put(menubar(fr.s, clock, title, active), 0, -MENUBAR_H * (1 - a))


def draw_cursor(fr: Frame, x: float, y: float, alpha: float = 1.0):
    fr.put(cursor(1.6 * fr.s), x - 2, y - 2, alpha)


# ---------------------------------------------------------------- scenes

def scene_hero(fr: Frame, t: float, still: bool):
    draw_brand(fr, 1.0 if still else ease_out(prog(t, 0, 0.5)))
    draw_caption(fr, "hero", t, still, max_w=800)
    cx, cy = 1135, fr.Hd / 2 + 20
    a = 1.0 if still else ease_back(prog(t, 0.35, 0.8))
    glow = glow_layer(fr.s)
    fr.put(glow, cx, cy, min(1.0, a) * 0.9, anchor="mm")
    size = 360 * fr.s
    icon_sh, pad = cached_shadow(("hero-icon", fr.s), lambda: logo("icon", 1024).resize(
        (round(size), round(size)), Image.LANCZOS), 18 * fr.s, 0.55, 12 * fr.s)
    if a > 0:
        fr.put(icon_sh, cx, cy, min(1.0, a * 2), scale=max(0.05, 0.6 + 0.4 * a), anchor="mm")
    for i, m in enumerate(MEETINGS[:4]):
        text = f"{m['time12']}  {m['title']}"
        layer, pad = cached_shadow(("hero-chip", i, fr.s), lambda: chip(1.7 * fr.s, text, "", dot=m["color"]),
                                   10 * fr.s, 0.5, 6 * fr.s)
        p = 1.0 if still else ease_out(prog(t, 1.0 + i * 0.3, 0.6))
        fr.put(layer, 1385 - pad / fr.s + (1 - p) * 60, cy + (i - 1.5) * 104, p, anchor="lm")


@functools.lru_cache(maxsize=None)
def glow_layer(s: float) -> Image.Image:
    size = int(900 * s)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = size * 0.22
    d.ellipse([size / 2 - r, size / 2 - r, size / 2 + r, size / 2 + r], fill=(255, 196, 60, 70))
    return im.filter(ImageFilter.GaussianBlur(size * 0.12))


CALLOUT_Z = 2.4


@functools.lru_cache(maxsize=None)
def status_callout(s: float, title: str) -> Image.Image:
    """The status item enlarged on a dark glass pill, with a caret up to the menu bar."""
    m = Sketch(1, 1, 1)
    w = 26 + 10 + m.text_w(title, BAR_FONT) + 44
    h = MENUBAR_H + 14
    sk = Sketch(w, h, s * CALLOUT_Z)
    sk.poly([(w / 2 - 12, 14.5), (w / 2, 4), (w / 2 + 12, 14.5)], (34, 37, 58, 245))
    sk.rect(0, 14, w, MENUBAR_H, r=18, fill=(34, 37, 58, 245), outline=(255, 255, 255, 60), width=1)
    sk.paste(logo("zoom", 256), 22, 14 + MENUBAR_H / 2 - 13, 26, 26)
    sk.text(58, 14 + MENUBAR_H / 2, title, BAR_FONT, False, fill=BAR_TXT, anchor="lm")
    return sk.done()


def scene_notify(fr: Frame, t: float, still: bool):
    """A reminder banner arrives while the menu bar counts down to the next meeting."""
    tick = still or t >= 1.7
    clock = CLOCK if tick else "Mon Dec 14  9:44 AM"
    title = STATUS_TITLE if tick else "Design review (in 16m)"
    bar_a = 1.0 if still else ease_out(prog(t, 0.0, 0.5))
    pop = 1.0 if still else ease_back(prog(t, 0.5, 0.7))
    fr.put(menubar(fr.s, clock, title, False), 0, -MENUBAR_H * (1 - bar_a))
    draw_brand(fr)
    draw_caption(fr, "notify", t, still)
    sx, w = bar_layout(clock, title)
    cx_item = sx + w / 2
    callout = cached_shadow(("callout", fr.s, title), lambda: status_callout(fr.s, title), 14 * fr.s, 0.55, 6 * fr.s)
    img, pad = callout
    cw = (img.width - 2 * pad) / fr.s
    cx = min(cx_item, 1880 - cw / 2)
    top = 120 if fr.Hd < 1100 else 170
    if pop >= 0.02:
        # grow out of the status item into the callout
        k = 1 / CALLOUT_Z + (1 - 1 / CALLOUT_Z) * pop
        x = cx_item + (cx - cx_item) * min(1.0, pop)
        y = (MENUBAR_H / 2) + (top + img.height / fr.s / 2 - pad / fr.s - MENUBAR_H / 2) * min(1.0, pop)
        fr.put(img, x, y, min(1.0, pop * 2.5), scale=max(0.05, k), anchor="mm")
    z = 2.3 * fr.s
    card, cpad = cached_shadow(("notif", z), lambda: notification(z, "Design review", "Starts in 15 minutes"),
                               11 * fr.s, 0.5, 5 * fr.s)
    nx = 1920 - 60 - 372 * 2.3 / 2
    ny = fr.Hd / 2 + (90 if fr.Hd < 1100 else 110)
    p = 1.0 if still else ease_out(prog(t, 1.7, 0.7))
    if p > 0:
        fr.put(card, nx + (1 - p) * 430, ny - (1 - p) * 18, p, anchor="mm")


TOOLS_ROW = [("meet", "Google Meet"), ("zoom", "Zoom"), ("teams", "Microsoft Teams"), ("webex", "Webex")]


def scene_tools(fr: Frame, t: float, still: bool):
    draw_menubar(fr, 1.0, True, active=False)
    draw_brand(fr)
    draw_caption(fr, "tools", t, still, max_w=760)
    tile = 196
    gap = 54
    x0 = 1880 - 40 - (4 * tile + 3 * gap)
    cy = fr.Hd / 2 + 10
    for i, (name, label) in enumerate(TOOLS_ROW):
        img, pad = cached_shadow(("tile", name, fr.s), lambda: tool_tile(tile / 100 * fr.s, name),
                                 14 * fr.s, 0.5, 8 * fr.s)
        p = 1.0 if still else ease_back(prog(t, 0.45 + i * 0.28, 0.55))
        cx = x0 + i * (tile + gap) + tile / 2
        if p > 0:
            fr.put(img, cx, cy - 20, min(1.0, p * 1.6), scale=max(0.05, 0.5 + 0.5 * p), anchor="mm")
        la = 1.0 if still else ease_out(prog(t, 0.7 + i * 0.28, 0.5))
        fr.put(label_layer(label, fr.s), cx, cy + tile / 2 + 22, la, anchor="mt")
    # One click: a Join chip under the row.
    if not still:
        pass


@functools.lru_cache(maxsize=None)
def label_layer(text: str, s: float, size: float = 26, fill=SUB) -> Image.Image:
    f = font(size * s, True)
    im = Image.new("RGBA", (int(f.getlength(text)) + 4, int(size * 1.4 * s)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2, 0), text, font=f, fill=fill)
    return im


def scene_day(fr: Frame, t: float, still: bool):
    draw_brand(fr)
    draw_caption(fr, "day", t, still, max_w=1000)
    opened = still or t > 0.55
    draw_menubar(fr, 1.0, True, active=opened)
    z = (1.72 if fr.Hd > 1100 else 1.5) * fr.s
    pop = popover(z)
    pop_sh, pad = cached_shadow(("pop", z), lambda: pop, 16 * fr.s, 0.6, 8 * fr.s)
    sx = status_item_x()
    px = min(1920 - 30 - pop.width / fr.s, sx - 40)
    py = MENUBAR_H + 10
    if still:
        fr.put(pop_sh, px - pad / fr.s, py - pad / fr.s)
        return
    p = ease_out(prog(t, 0.6, 0.65))
    if p > 0:
        h = max(1, int(pop_sh.height * p))
        fr.put(pop_sh.crop((0, 0, pop_sh.width, h)), px - pad / fr.s, py - pad / fr.s, min(1.0, p * 2))
    # pointer: travel to the status item, click, then rest on the first Join chip
    m1 = ease_io(prog(t, 0.0, 0.5))
    x, y = 1100 + (status_item_center() - 1100) * m1, 620 + (34 - 620) * m1
    m2 = ease_io(prog(t, 1.6, 0.8))
    jx = px + (380 - 12 - 8) * z / fr.s  # rest on the Join chip's lower-right edge, clear of its label
    jy = py + (45 + 34 + 11 + 17) * z / fr.s
    x, y = x + (jx - x) * m2, y + (jy - y) * m2
    draw_cursor(fr, x, y)


def scene_leave(fr: Frame, t: float, still: bool):
    """The pretty popover with the in-person lunch's travel-time row."""
    draw_brand(fr)
    draw_caption(fr, "leave", t, still, max_w=900)
    draw_menubar(fr, 1.0, True, active=still or t > 0.55)
    z = (1.72 if fr.Hd > 1100 else 1.5) * fr.s
    leave = 1.0 if still else round(ease_out(prog(t, 1.5, 0.6)) * 10) / 10
    pop = popover(z, leave)
    pop_sh, pad = cached_shadow(("pop", z, leave), lambda: pop, 16 * fr.s, 0.6, 8 * fr.s)
    sx = status_item_x()
    px = min(1920 - 30 - pop.width / fr.s, sx - 40)
    py = MENUBAR_H + 10
    # Lunch with Maya is the third card: header 45, label 34, two cards of 87 + 8.
    card_y = py + (45 + 34 + 2 * 95) * z / fr.s
    if still:
        fr.put(pop_sh, px - pad / fr.s, py - pad / fr.s)
        return
    p = ease_out(prog(t, 0.6, 0.65))
    if p > 0:
        h = max(1, int(pop_sh.height * p))
        fr.put(pop_sh.crop((0, 0, pop_sh.width, h)), px - pad / fr.s, py - pad / fr.s, min(1.0, p * 2))
    # pointer: click the status item, then come to rest beside the leave row
    m1 = ease_io(prog(t, 0.0, 0.5))
    x, y = 1100 + (status_item_center() - 1100) * m1, 620 + (34 - 620) * m1
    m2 = ease_io(prog(t, 1.4, 0.8))
    tx = px + 330 * z / fr.s
    ty = card_y + 118 * z / fr.s
    x, y = x + (tx - x) * m2, y + (ty - y) * m2
    draw_cursor(fr, x, y)


def wave_heights(n: int, t: float, live: bool) -> list[float]:
    out = []
    for i in range(n):
        u = (i - (n - 1) / 2) / ((n - 1) / 2)
        env = math.exp(-(u * 1.55) ** 2)
        base = 0.55 + 0.45 * math.sin(i * 1.7 + 0.4) * math.sin(i * 0.53 + 1.1)
        if live:
            base = 0.55 + 0.45 * math.sin(i * 1.7 + t * 6.1) * math.sin(i * 0.53 + t * 3.7 + 1.1)
        out.append(0.08 + 0.92 * env * (0.35 + 0.65 * abs(base)))
    return out


def draw_waveform(fr: Frame, cx: float, cy: float, t: float, still: bool, grow: float):
    n, bw, gap, hmax = 41, 12, 9, 330
    total = n * bw + (n - 1) * gap
    layer = Image.new("RGBA", (fr.P(total + 40), fr.P(hmax + 40)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    hs = wave_heights(n, t, not still)
    for i, h in enumerate(hs):
        u = i / (n - 1)
        col = (int(255), int(204 - 120 * abs(u - 0.5) * 2 * 0.9), int(70 + 10 * u), 255)
        hh = max(bw, h * hmax * grow)
        x = 20 + i * (bw + gap)
        y = 20 + (hmax - hh) / 2
        d.rounded_rectangle([fr.P(x), fr.P(y), fr.P(x + bw), fr.P(y + hh)], radius=fr.P(bw / 2), fill=col)
    gl = layer.filter(ImageFilter.GaussianBlur(fr.P(14)))
    gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.55)))
    fr.put(gl, cx, cy, 1.0, anchor="mm")
    fr.put(layer, cx, cy, 1.0, anchor="mm")


def scene_transcribe(fr: Frame, t: float, still: bool):
    draw_brand(fr)
    draw_caption(fr, "transcribe", t, still, max_w=760)
    cx, cy = 1395, fr.Hd / 2 - 20
    grow = 1.0 if still else ease_out(prog(t, 0.2, 0.9))
    draw_waveform(fr, cx, cy, t, still, grow)
    secs = 12 * 60 + 4 + (0 if still else int(t))
    pulse = 5 if still else int(5 + 5 * math.sin(t * 4.5))
    ban = transcription_banner(1.9 * fr.s, f"{secs // 60}:{secs % 60:02d}", pulse)
    bsh, pad = cached_shadow(("ban", fr.s, secs, pulse), lambda: ban, 14 * fr.s, 0.55, 6 * fr.s)
    bp = 1.0 if still else ease_out(prog(t, 0.8, 0.6))
    fr.put(bsh, cx, cy - 250 - (1 - bp) * 30, bp, anchor="mm")
    lk = chip(1.7 * fr.s, "Transcribed on your Mac", "lock")
    lp = 1.0 if still else ease_out(prog(t, 1.4, 0.6))
    fr.put(lk, cx, cy + 240 + (1 - lp) * 20, lp, anchor="mm")


def scene_outro(fr: Frame, t: float, with_badge: bool):
    p = ease_out(prog(t, 0.1, 0.8))
    size = 210 * fr.s
    icon = logo("icon", 1024).resize((round(size), round(size)), Image.LANCZOS)
    cy = fr.Hd / 2 - (60 if with_badge else 0)
    name = label_layer("Meeting Notifier", fr.s, 96, WHITE)
    total = 210 + 36 + name.width / fr.s
    x0 = 960 - total / 2
    fr.put(glow_layer(fr.s), x0 + 105, cy, p * 0.8, anchor="mm")
    fr.put(icon, x0 + 105, cy, p, scale=0.7 + 0.3 * p, anchor="mm")
    fr.put(name, x0 + 246 + (1 - p) * 30, cy + 8, p, anchor="lm")
    if with_badge:
        b = badge(int(86 * fr.s))
        fr.put(b, 960, cy + 190, ease_out(prog(t, 0.7, 0.5)), anchor="mm")


SCENES = [
    ("hero", scene_hero, 4.0),
    ("notify", scene_notify, 4.6),
    ("tools", scene_tools, 3.8),
    ("day", scene_day, 4.6),
    ("leave", scene_leave, 4.8),
    ("transcribe", scene_transcribe, 4.6),
    ("outro", None, 2.8),
]
XFADE = 0.4


def render_scene(i: int, t: float, W: int, H: int, still: bool, with_badge: bool = False) -> Image.Image:
    fr = Frame(W, H)
    name, fn, dur = SCENES[i]
    if fn is None:
        scene_outro(fr, t, with_badge)
    else:
        fn(fr, t, still)
    return fr.img


# ---------------------------------------------------------------- targets

def render_stills():
    out = OUT / "screenshots"
    out.mkdir(parents=True, exist_ok=True)
    for n, (name, fn, _) in enumerate(SCENES[:-1], 1):
        img = render_scene(n - 1, 99.0, 2560, 1600, True).convert("RGB")
        path = out / f"{n:02d}-{name}.png"
        img.save(path, optimize=True)
        print(path)


def render_video(with_badge: bool, path: Path):
    W, H = 1920, 1080
    total = sum(d for _, _, d in SCENES)
    frames = round(total * FPS)
    starts = []
    acc = 0.0
    for _, _, d in SCENES:
        starts.append(acc)
        acc += d
    silent = path.with_suffix(".video.mp4")
    enc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high",
        "-level:v", "4.0", "-pix_fmt", "yuv420p", "-b:v", "11M", "-minrate", "11M", "-maxrate", "11M",
        "-bufsize", "11M", "-x264-params", "nal-hrd=cbr:force-cfr=1", "-g", "30",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-t", f"{frames / FPS:.3f}", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)
    for f in range(frames):
        T = f / FPS
        i = max(k for k in range(len(SCENES)) if starts[k] <= T + 1e-9)
        t = T - starts[i]
        img = render_scene(i, t, W, H, False, with_badge)
        if i > 0 and t < XFADE:
            prev = render_scene(i - 1, SCENES[i - 1][2], W, H, False, with_badge)
            img = Image.blend(prev, img, ease_io(t / XFADE))
        enc.stdin.write(img.convert("RGB").tobytes())
        if f % 90 == 0:
            print(f"  frame {f}/{frames}", flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("ffmpeg failed")
    silent.unlink(missing_ok=True)
    print(path)


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "all"
    if target in ("stills", "all"):
        render_stills()
    if target in ("video", "all"):
        OUT.mkdir(parents=True, exist_ok=True)
        render_video(True, OUT / "app-preview.mp4")
    if target.startswith("frame:"):
        # frame:<seconds>[:badge] renders one video frame for review.
        parts = target.split(":")
        T = float(parts[1])
        acc = 0.0
        for i, (_, _, d) in enumerate(SCENES):
            if T < acc + d or i == len(SCENES) - 1:
                img = render_scene(i, T - acc, 1920, 1080, False, len(parts) > 2)
                break
            acc += d
        dest = Path("/tmp") / f"mn-frame-{T:05.2f}.png"
        img.convert("RGB").save(dest)
        print(dest)


if __name__ == "__main__":
    main()
