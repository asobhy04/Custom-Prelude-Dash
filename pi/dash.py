#!/usr/bin/env python3
"""
dash.py - 1992 Honda Prelude Si digital dash (Raspberry Pi side)

Reads the Arduino's serial stream and draws:
  speedometer, tachometer, odometer, turn signals, high beam, SRS light.

The Pi stores NOTHING. The Arduino keeps the odometer, so the Pi can run
with a read-only filesystem and survive having its power cut at any time.

Usage:
  python3 dash.py                       # read from Arduino on /dev/ttyUSB0 or /dev/ttyACM0
  python3 dash.py --port /dev/ttyACM0   # pick the port yourself
  python3 dash.py --demo                # fake data, no Arduino needed
  python3 dash.py --demo --windowed     # test on a desktop PC
  python3 dash.py --demo --screenshot out.png   # render one frame and exit
  python3 dash.py --theme neon                # synthwave look (default is vfd)
  python3 dash.py --theme modern              # round-gauge look
  python3 dash.py --size 800x480 --rotate 0   # a different screen
"""

import argparse
import glob
import math
import os
import sys
import threading
import time

import pygame

# ---------------- Display settings ----------------
# Screen as you look at it in the car (after rotation).
# Waveshare 11.9" HDMI LCD: 1480 x 320 landscape. The panel itself is
# 320 x 1480 portrait, so the dash draws sideways and rotates the picture.
WIDTH, HEIGHT = 1480, 320
MODERN_W, MODERN_H = 800, 480     # the round-gauge theme is drawn at this size, then scaled
ROTATE = 90                     # 0, 90 or 270. Picture upside down? use 270.
FPS = 60                        # the Pi 4 has headroom for this; drop to 30 to save power/heat
REDLINE = 7000                  # H23A1 redline (adjust for your engine)
TACH_MAX = 9000
SPEED_MAX = 160                 # mph shown on the speed arc
LINK_TIMEOUT = 1.0              # seconds without data => "NO SIGNAL"

# Night dimming: when the parking lights/headlights are on, the screen dims.
DAY_BRIGHTNESS = 1.0            # 0.0 - 1.0
NIGHT_BRIGHTNESS = 0.35         # 0.0 - 1.0  (raise if too dark, lower if too bright)
DIM_FADE = 0.08                 # how fast it fades between the two (per 1/30 s)

# Colours
BG        = (8, 9, 12)
DIM       = (40, 44, 52)
TICK      = (150, 156, 168)
TEXT      = (235, 238, 242)
SUBTEXT   = (120, 126, 138)
ACCENT    = (255, 140, 30)      # Honda-ish amber
RED       = (235, 50, 45)
GREEN     = (40, 220, 90)
BLUE      = (60, 130, 255)
OFF_ICON  = (30, 33, 40)


# ---------------- Shared state ----------------
class DashState:
    def __init__(self):
        self.lock = threading.Lock()
        self.rpm = 0
        self.mph = 0.0
        self.odo_tenths = 0
        self.left = self.right = self.high = self.srs = self.lights = False
        self.last_update = 0.0

    def update(self, rpm, mph, odo, flags):
        with self.lock:
            self.rpm = rpm
            self.mph = mph
            self.odo_tenths = odo
            self.left = bool(flags & 0x01)
            self.right = bool(flags & 0x02)
            self.high = bool(flags & 0x04)
            self.srs = bool(flags & 0x08)
            self.lights = bool(flags & 0x10)
            self.last_update = time.monotonic()

    def snapshot(self):
        with self.lock:
            return dict(rpm=self.rpm, mph=self.mph, odo=self.odo_tenths,
                        left=self.left, right=self.right, high=self.high,
                        srs=self.srs, lights=self.lights, age=time.monotonic() - self.last_update)


def parse_line(line):
    """'$D,<rpm>,<mph10>,<odo tenths>,<flags>' -> tuple or None."""
    if not line.startswith("$D,"):
        return None
    parts = line[3:].split(",")
    if len(parts) != 4:
        return None
    try:
        rpm, mph10, odo, flags = (int(p) for p in parts)
    except ValueError:
        return None
    return rpm, mph10 / 10.0, odo, flags


# ---------------- Data sources ----------------
def find_port():
    ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
    return ports[0] if ports else None


def serial_reader(state, port_arg, stop):
    import serial  # pyserial
    while not stop.is_set():
        port = port_arg or find_port()
        if not port:
            time.sleep(1)
            continue
        try:
            with serial.Serial(port, 115200, timeout=1) as ser:
                while not stop.is_set():
                    raw = ser.readline()
                    if not raw:
                        continue
                    parsed = parse_line(raw.decode("ascii", "ignore").strip())
                    if parsed:
                        state.update(*parsed)
        except (serial.SerialException, OSError):
            time.sleep(1)  # Arduino unplugged / rebooting - keep retrying


def demo_reader(state, stop):
    t0 = time.monotonic()
    odo = 1873452
    while not stop.is_set():
        t = time.monotonic() - t0
        mph = max(0.0, 45 + 40 * math.sin(t / 4))
        gear_ratio = [0, 120, 75, 52, 40, 32]
        gear = min(5, 1 + int(mph // 22))
        rpm = int(max(800, mph * gear_ratio[gear] * 1.0)) if mph > 2 else 820
        odo += 0  # odometer is advanced by the Arduino in real use
        flags = 0
        if int(t) % 10 < 4 and int(t * 2.5) % 2 == 0:
            flags |= 0x01
        if 5 <= int(t) % 10 < 8 and int(t * 2.5) % 2 == 0:
            flags |= 0x02
        if int(t) % 14 < 6:
            flags |= 0x04
        if t < 6:
            flags |= 0x08        # SRS lamp does a bulb check at key-on
        if int(t) % 30 >= 15:
            flags |= 0x10        # headlights on half the time -> dims
        state.update(rpm, round(mph, 1), odo + int(t * mph / 360), flags)
        time.sleep(0.05)


# ---------------- Drawing helpers ----------------
def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy - r * math.sin(a)


def draw_arc_band(surf, cx, cy, r_out, r_in, a0, a1, color, steps=None):
    """Filled ring segment from angle a0 to a1 (degrees, counter-clockwise from +x)."""
    if abs(a1 - a0) < 0.1:
        return
    steps = steps or max(2, int(abs(a1 - a0) / 2))
    pts = [polar(cx, cy, r_out, a0 + (a1 - a0) * i / steps) for i in range(steps + 1)]
    pts += [polar(cx, cy, r_in, a1 + (a0 - a1) * i / steps) for i in range(steps + 1)]
    pygame.draw.polygon(surf, color, pts)


def draw_tach(surf, fonts, cx, cy, r, rpm):
    start, end = 225, -45                  # 270 degree sweep, clockwise
    span = start - end

    def ang(v):
        return start - span * min(max(v, 0), TACH_MAX) / TACH_MAX

    draw_arc_band(surf, cx, cy, r, r - 18, ang(0), ang(TACH_MAX), DIM)
    draw_arc_band(surf, cx, cy, r, r - 18, ang(REDLINE), ang(TACH_MAX), (90, 22, 20))

    # live bar
    color = RED if rpm >= REDLINE else (ACCENT if rpm >= REDLINE - 1000 else GREEN)
    draw_arc_band(surf, cx, cy, r, r - 18, ang(0), ang(rpm), color)

    for k in range(0, TACH_MAX // 1000 + 1):
        a = ang(k * 1000)
        p1, p2 = polar(cx, cy, r - 24, a), polar(cx, cy, r - 40, a)
        pygame.draw.line(surf, RED if k * 1000 >= REDLINE else TICK, p1, p2, 3)
        lbl = fonts["small"].render(str(k), True, RED if k * 1000 >= REDLINE else TICK)
        lx, ly = polar(cx, cy, r - 60, a)
        surf.blit(lbl, lbl.get_rect(center=(lx, ly)))
        if k < TACH_MAX // 1000:
            a2 = ang(k * 1000 + 500)
            pygame.draw.line(surf, TICK, polar(cx, cy, r - 24, a2), polar(cx, cy, r - 32, a2), 2)

    txt = fonts["big"].render(f"{rpm:,}", True, color if rpm >= REDLINE - 1000 else TEXT)
    surf.blit(txt, txt.get_rect(center=(cx, cy + 8)))
    unit = fonts["small"].render("RPM", True, SUBTEXT)
    surf.blit(unit, unit.get_rect(center=(cx, cy + 58)))
    unit2 = fonts["tiny"].render("x1000", True, SUBTEXT)
    surf.blit(unit2, unit2.get_rect(center=(cx, cy + 92)))


def draw_speedo(surf, fonts, cx, cy, r, mph):
    start, end = 225, -45
    span = start - end

    def ang(v):
        return start - span * min(max(v, 0), SPEED_MAX) / SPEED_MAX

    draw_arc_band(surf, cx, cy, r, r - 18, ang(0), ang(SPEED_MAX), DIM)
    draw_arc_band(surf, cx, cy, r, r - 18, ang(0), ang(mph), BLUE)

    for v in range(0, SPEED_MAX + 1, 20):
        a = ang(v)
        pygame.draw.line(surf, TICK, polar(cx, cy, r - 24, a), polar(cx, cy, r - 40, a), 3)
        lbl = fonts["small"].render(str(v), True, TICK)
        lx, ly = polar(cx, cy, r - 62, a)
        surf.blit(lbl, lbl.get_rect(center=(lx, ly)))
        if v < SPEED_MAX:
            a2 = ang(v + 10)
            pygame.draw.line(surf, TICK, polar(cx, cy, r - 24, a2), polar(cx, cy, r - 32, a2), 2)

    txt = fonts["huge"].render(f"{int(round(mph))}", True, TEXT)
    surf.blit(txt, txt.get_rect(center=(cx, cy + 4)))
    unit = fonts["small"].render("MPH", True, SUBTEXT)
    surf.blit(unit, unit.get_rect(center=(cx, cy + 58)))


def draw_arrow(surf, cx, cy, size, direction, on):
    """direction -1 = left, +1 = right"""
    color = GREEN if on else OFF_ICON
    d = direction
    s = size
    pts = [
        (cx + d * s, cy),
        (cx + d * 0.1 * s, cy - 0.8 * s),
        (cx + d * 0.1 * s, cy - 0.35 * s),
        (cx - d * s, cy - 0.35 * s),
        (cx - d * s, cy + 0.35 * s),
        (cx + d * 0.1 * s, cy + 0.35 * s),
        (cx + d * 0.1 * s, cy + 0.8 * s),
    ]
    pygame.draw.polygon(surf, color, pts)


def draw_high_beam(surf, cx, cy, on):
    color = BLUE if on else OFF_ICON
    # headlamp body (D shape)
    rect = pygame.Rect(0, 0, 34, 40)
    rect.center = (cx + 12, cy)
    pygame.draw.ellipse(surf, color, rect)
    pygame.draw.rect(surf, color, (cx + 12, cy - 20, 18, 40))
    pygame.draw.rect(surf, BG, (cx + 30, cy - 20, 6, 40))
    # beams
    for i in range(5):
        y = cy - 16 + i * 8
        pygame.draw.line(surf, color, (cx - 22, y), (cx - 2, y), 4)


def draw_srs(surf, fonts, cx, cy, on):
    color = RED if on else OFF_ICON
    rect = pygame.Rect(0, 0, 92, 40)
    rect.center = (cx, cy)
    pygame.draw.rect(surf, color, rect, border_radius=6, width=0 if on else 2)
    t = fonts["label"].render("SRS", True, (255, 255, 255) if on else OFF_ICON)
    surf.blit(t, t.get_rect(center=rect.center))


def draw_odometer(surf, fonts, cx, cy, odo_tenths):
    miles = odo_tenths // 10
    tenth = odo_tenths % 10
    whole = fonts["mono"].render(f"{miles:06d}", True, TEXT)
    dec = fonts["mono"].render(f"{tenth}", True, ACCENT)
    w = whole.get_width() + 10 + dec.get_width()
    box = pygame.Rect(0, 0, w + 34, whole.get_height() + 12)
    box.center = (cx, cy)
    pygame.draw.rect(surf, (18, 20, 26), box, border_radius=6)
    pygame.draw.rect(surf, DIM, box, width=2, border_radius=6)
    x = box.x + 17
    surf.blit(whole, (x, box.y + 6))
    pygame.draw.rect(surf, ACCENT, (x + whole.get_width() + 3, box.bottom - 14, 4, 4))
    surf.blit(dec, (x + whole.get_width() + 10, box.y + 6))
    lbl = fonts["tiny"].render("ODO  mi", True, SUBTEXT)
    surf.blit(lbl, lbl.get_rect(center=(cx, box.bottom + 14)))


def load_fonts():
    def f(size, bold=True, mono=False):
        name = "dejavusansmono" if mono else "dejavusans"
        path = pygame.font.match_font(name, bold=bold)
        return pygame.font.Font(path, size)  # path=None falls back to pygame's built-in font
    return {
        "huge": f(80), "big": f(46), "label": f(24),
        "small": f(20), "tiny": f(14, bold=False), "mono": f(34, mono=True),
    }


def draw_frame(surf, fonts, s):
    surf.fill(BG)
    gauge_r = 150
    draw_tach(surf, fonts, 165, 225, gauge_r, s["rpm"])
    draw_speedo(surf, fonts, MODERN_W - 165, 225, gauge_r, s["mph"])

    # centre column: indicators
    cx = MODERN_W // 2
    draw_arrow(surf, 40, 40, 24, -1, s["left"])
    draw_arrow(surf, MODERN_W - 40, 40, 24, +1, s["right"])
    draw_high_beam(surf, cx, 120, s["high"])
    draw_srs(surf, fonts, cx, 210, s["srs"])
    draw_odometer(surf, fonts, cx, MODERN_H - 62, s["odo"])

    if s["age"] > LINK_TIMEOUT:
        msg = fonts["label"].render("NO SIGNAL FROM ARDUINO", True, RED)
        r = msg.get_rect(center=(cx, 300))
        pygame.draw.rect(surf, BG, r.inflate(16, 8))
        surf.blit(msg, r)


# ---------------- Night dimming ----------------
class Dimmer:
    """Uses the screen's real backlight if the Pi exposes one (official DSI
    touchscreen and some others); otherwise darkens the picture in software,
    which works on any HDMI screen."""

    def __init__(self):
        self.path = None
        self.max = 255
        self.last = None
        for dev in glob.glob("/sys/class/backlight/*"):
            try:
                with open(os.path.join(dev, "max_brightness")) as f:
                    self.max = int(f.read().strip())
                test = os.path.join(dev, "brightness")
                if os.access(test, os.W_OK):
                    self.path = test
                    break
            except (OSError, ValueError):
                pass

    def apply(self, surf, level):
        level = min(1.0, max(0.05, level))
        if self.path:
            val = int(round(level * self.max))
            if val != self.last:
                try:
                    with open(self.path, "w") as f:
                        f.write(str(val))
                    self.last = val
                except OSError:
                    self.path = None      # fall back to software dimming
            return
        if level < 0.99:
            v = int(level * 255)
            if getattr(self, "_gray", None) is None or self._gray.get_size() != surf.get_size():
                self._gray = pygame.Surface(surf.get_size())
                self._gray_v = None
            if self._gray_v != v:
                self._gray.fill((v, v, v))
                self._gray_v = v
            # blit-multiply is much faster than fill-multiply on a full frame
            surf.blit(self._gray, (0, 0), special_flags=pygame.BLEND_MULT)


# ---------------- Main ----------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--showfps", action="store_true", help="show the frame rate in the corner")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--windowed", action="store_true")
    ap.add_argument("--screenshot", metavar="PNG")
    ap.add_argument("--theme", choices=["vfd", "neon", "modern"], default="vfd",
                    help="vfd = 80s digital cluster (default), neon = synthwave, modern = round gauges")
    ap.add_argument("--size", metavar="WxH", help=f"screen size as seen in the car (default {WIDTH}x{HEIGHT})")
    ap.add_argument("--rotate", type=int, choices=[0, 90, 270], default=ROTATE,
                    help=f"rotate the picture for portrait-native panels (default {ROTATE})")
    args = ap.parse_args()

    if args.screenshot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    pygame.init()
    flags = 0 if args.windowed or args.screenshot else pygame.FULLSCREEN
    size = tuple(int(v) for v in args.size.lower().split("x")) if args.size else (WIDTH, HEIGHT)
    rotate = 0 if args.screenshot or args.windowed else args.rotate
    physical = (size[1], size[0]) if rotate in (90, 270) else size
    display = pygame.display.set_mode(physical, flags)
    screen = pygame.Surface(size) if rotate else display
    pygame.display.set_caption("Prelude Dash")
    pygame.mouse.set_visible(False)
    fonts = load_fonts()
    if args.theme in ("neon", "vfd"):
        from theme_retro import RetroDash
        retro = RetroDash(screen, style=args.theme)
        render = lambda st: retro.draw(st)
    else:
        modern = pygame.Surface((MODERN_W, MODERN_H))
        def render(st):
            draw_frame(modern, fonts, st)
            sw, sh = screen.get_size()
            k = min(sw / MODERN_W, sh / MODERN_H)
            img = pygame.transform.smoothscale(modern, (int(MODERN_W * k), int(MODERN_H * k)))
            screen.fill(BG)
            screen.blit(img, img.get_rect(center=(sw // 2, sh // 2)))

    state = DashState()
    stop = threading.Event()
    if args.demo:
        threading.Thread(target=demo_reader, args=(state, stop), daemon=True).start()
    else:
        threading.Thread(target=serial_reader, args=(state, args.port, stop), daemon=True).start()

    if args.screenshot:
        time.sleep(1.2)
        s = state.snapshot()
        s.update(rpm=5850, mph=72.4, left=True, high=True, srs=False, age=0)
        render(s)
        pygame.image.save(screen, args.screenshot)
        stop.set()
        return

    clock = pygame.time.Clock()
    shown_rpm, shown_mph = 0.0, 0.0
    brightness = DAY_BRIGHTNESS
    # same feel at any frame rate (constants were tuned at 30 fps)
    smooth = 1 - (1 - 0.35) ** (30 / FPS)
    fade = 1 - (1 - DIM_FADE) ** (30 / FPS)
    dimmer = Dimmer()
    try:
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                    return
            s = state.snapshot()
            # light smoothing so needles don't jitter
            shown_rpm += (s["rpm"] - shown_rpm) * smooth
            shown_mph += (s["mph"] - shown_mph) * smooth
            s["rpm"] = int(round(shown_rpm / 10) * 10)
            s["mph"] = shown_mph
            render(s)
            target = NIGHT_BRIGHTNESS if s["lights"] else DAY_BRIGHTNESS
            brightness += (target - brightness) * fade
            dimmer.apply(screen, brightness)
            if args.showfps:
                img = fonts["tiny"].render(f"{clock.get_fps():.0f} fps", True, (255, 255, 0))
                screen.blit(img, (4, 2))
            if rotate:
                display.blit(pygame.transform.rotate(screen, -rotate), (0, 0))
            pygame.display.flip()
            clock.tick(FPS)
    finally:
        stop.set()
        pygame.quit()


if __name__ == "__main__":
    sys.exit(main())
