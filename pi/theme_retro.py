"""
theme_retro.py - retro dash in two styles:
  "neon" (default) - retro-futuristic: neon cyan/magenta, perspective grid,
                     scanlines, sci-fi typeface
  "vfd"            - plain 1980s vacuum-fluorescent look

Two hand-made layouts, picked automatically from the screen shape:
  "wide"    - ultra-wide bar screens, e.g. Waveshare 11.9" (1480 x 320)
  "classic" - everything else (1280 x 400, 800 x 480, ...)
The chosen layout is scaled to fit the screen with its aspect kept.
"""
import os
from types import SimpleNamespace

import pygame

TACH_MAX = 9000
REDLINE = 7000
SEGMENTS = 60                       # 150 rpm per bar
GLOW = True                         # set False if the Pi can't keep up

HERE = os.path.dirname(os.path.abspath(__file__))

STYLES = {
    # Modeled on an 80s factory digital cluster: aqua-green VFD glow, red
    # redline zone, blue high beam, thin teal frames with angled corners.
    "vfd": dict(
        LIT=(30, 215, 140),         # aqua-green VFD
        GLOW_MUL=(90, 120, 80),     # glow tint/strength (keeps the green from washing to cyan)
        GHOST=(7, 34, 30),          # unlit segments, faintly visible
        FRAME=(26, 170, 140),       # thin teal frame lines (glow a little)
        HATCH=(14, 70, 60),         # striped side panels
        SLOT=(10, 22, 22),          # dark indicator windows
        RED=(255, 52, 32),          # redline + SRS
        RED_GH=(110, 22, 14),       # red-zone outlines when unlit
        RED_DIM=(40, 9, 6),         # unlit red digits / SRS
        BLUE=(40, 115, 255),        # high beam
        BLUE_GH=(10, 22, 50),
        BG=(3, 9, 10), BG2=(6, 18, 19),
        ACCENT=(26, 170, 140), TAG=(26, 170, 140),
        FONT=None,                  # plain bold sans, like the factory cluster
        grid=False, scanlines=False, gradient=None,
        frame_glow=True, shadow=None, tags=False, brackets=False,
        chamfer=14,                 # angled box corners
        red_outline=True,           # unlit red zone drawn as outlined boxes
        odo_window=True,            # odometer digits in their own window
    ),
    "neon": dict(
        LIT=(0, 235, 255),          # neon cyan
        GHOST=(12, 20, 46),         # unlit segments: deep indigo
        FRAME=(200, 40, 170),       # magenta frame lines (glow)
        HATCH=(60, 20, 90),
        SLOT=(24, 10, 44),
        RED=(255, 40, 64),          # hot red: redline, SRS
        RED_GH=(60, 10, 20),
        BLUE=(70, 150, 255),
        BLUE_GH=(18, 22, 60),
        BG=(5, 2, 16),              # top of background
        BG2=(24, 6, 44),            # bottom of background (purple haze)
        ACCENT=(255, 70, 220),      # corner brackets
        TAG=(170, 110, 255),        # small HUD captions
        FONT="fonts/Orbitron.ttf",
        grid=True,                  # perspective "horizon" grid behind the tach
        scanlines=True,             # CRT scanlines
        gradient=[(0.0, (0, 235, 255)), (0.55, (130, 100, 255)), (1.0, (255, 50, 210))],
        frame_glow=True,
        shadow=(110, 16, 100),      # magenta offset shadow behind speed digits
    ),
}
STYLE = "vfd"


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _gradient(stops, t):
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return _mix(c0, c1, (t - t0) / (t1 - t0) if t1 > t0 else 0)
    return stops[-1][1]


# seven-segment map: a b c d e f g
SEG = {
    "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc",
    "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg",
    " ": "", "-": "g",
}

LAYOUTS = {
    "classic": dict(
        size=(1280, 520),
        tach=dict(x0=110, x1=780, base=440, rise=220, thick=52, taper=16, num_dy=26, num_size=30),
        rpm_label=(140, 482, 17),
        frame_lines=[[(70, 470), (70, 380), (160, 380), (300, 175), (1060, 175), (1100, 215),
                      (1215, 215), (1215, 495), (870, 495), (840, 470), (360, 470), (330, 495),
                      (70, 495), (70, 470)],
                     [(820, 228), (1035, 228), (1035, 262)]],
        frame_boxes=[(815, 262, 1035, 480), (1050, 262, 1200, 480)],
        slots=[(470, 40, 610, 96), (710, 40, 850, 96)],
        hatch=[(24, 40, 11, 16, 90, 4.5, +1), (1256, 40, 11, 16, 90, 4.5, -1)],
        arrow_l=(395, 68), arrow_r=(925, 68), arrow_size=30,
        high=(660, 68), srs=(540, 68, 30), nolink=(780, 68, 22),
        speed=dict(x=824, dx=70, y=290, w=52, h=130),
        mph=(1025, 470, 24),
        odo=dict(x=1058, dx=20, y=320, w=13, h=40, t=4),
        odo_label=(1062, 290, 18), mi_label=(1190, 290, 15),
        grid=(71, 300, 812, 469, 300, 450),        # x0, y0, x1, y1, horizon y, vanishing x
        tags=[("TACHOMETER", 420, 175), ("VELOCITY", 925, 262), ("ODO  MI", 1125, 262)],
        brackets=[(815, 262, 1035, 480), (1050, 262, 1200, 480)],
        odo_window=(1053, 310, 1197, 370),
    ),
    "wide": dict(
        size=(1480, 320),
        tach=dict(x0=50, x1=860, base=262, rise=170, thick=40, taper=12, num_dy=22, num_size=24),
        rpm_label=(160, 298, 15),
        frame_lines=[[(25, 312), (25, 215), (60, 215), (150, 40), (890, 40), (890, 312), (25, 312)]],
        frame_boxes=[(905, 40, 1135, 312), (1150, 112, 1460, 240)],
        slots=[(1150, 252, 1460, 312)],
        hatch=[(4, 44, 9, 19, 136, 4.63, +1)],     # striped panel left of the tach frame
        odo_window=(1166, 148, 1446, 232),
        # turn signals side by side with the high beam between them, above the odometer
        arrow_l=(1200, 74), arrow_r=(1410, 74), arrow_size=30,
        high=(1305, 74),
        # SRS below the odometer
        srs=(1305, 282, 28), nolink=(1020, 22, 16),
        speed=dict(x=920, dx=68, y=62, w=54, h=190),
        mph=(1127, 306, 20),
        odo=dict(x=1178, dx=34, y=158, w=26, h=66, t=6),
        odo_label=(1164, 132, 16), mi_label=(1447, 132, 14),
        grid=(26, 150, 889, 311, 150, 470),
        tags=[("TACHOMETER", 300, 40), ("VELOCITY", 1020, 40), ("ODOMETER  MI", 1305, 112)],
        brackets=[(905, 40, 1135, 312), (1150, 112, 1460, 240), (1150, 252, 1460, 312)],
    ),
}


def pick_layout(size):
    w, h = size
    return "wide" if w / h >= 3.2 else "classic"


class RetroDash:
    def __init__(self, screen, layout=None, style=None):
        self.screen = screen
        self.c = SimpleNamespace(**STYLES[style or STYLE])
        self.name = layout or pick_layout(screen.get_size())
        self.L = LAYOUTS[self.name]
        dw, dh = self.L["size"]
        sw, sh = screen.get_size()
        self.k = min(sw / dw, sh / dh)
        self.ox = (sw - dw * self.k) / 2
        self.oy = (sh - dh * self.k) / 2
        self.size = (sw, sh)
        self._font_cache = {}
        self._tach_geom = self._build_tach_geometry()
        self.base = pygame.Surface(self.size)
        self.static_lit = pygame.Surface(self.size)
        self.scan = None
        if self.c.scanlines:
            self.scan = pygame.Surface(self.size)
            self.scan.fill((255, 255, 255))
            for y in range(0, sh, 3):
                pygame.draw.line(self.scan, (196, 196, 206), (0, y), (sw, y))
        self._draw_static()

    # ---------------- coordinate helpers ----------------
    def P(self, x, y):
        return (self.ox + x * self.k, self.oy + y * self.k)

    def S(self, v):
        return max(1, int(round(v * self.k)))

    def poly(self, surf, color, pts, width=0):
        pygame.draw.polygon(surf, color, [self.P(*p) for p in pts], width and self.S(width))

    def lines(self, surf, color, pts, width=2):
        pygame.draw.lines(surf, color, False, [self.P(*p) for p in pts], self.S(width))

    def font(self, size, bold=True):
        key = (size, bold)
        if key not in self._font_cache:
            if self.c.FONT:
                f = pygame.font.Font(os.path.join(HERE, self.c.FONT), self.S(size))
                f.set_bold(bold and size >= 20)
            else:
                f = pygame.font.Font(pygame.font.match_font("dejavusans", bold=bold), self.S(size))
            self._font_cache[key] = f
        return self._font_cache[key]

    def label(self, surf, s, x, y, size, color, anchor="center", italic_skew=True):
        img = self.font(size).render(s, True, color)
        r = img.get_rect()
        setattr(r, anchor, self.P(x, y))
        surf.blit(img, r)

    # ---------------- seven segment ----------------
    def seven(self, lit, ghost, x, y, w, h, ch, color, ghost_color, t=None, slant=0.08):
        """Digit with top-left at (x, y). Unlit segments drawn in ghost colour."""
        t = t or w * 0.2
        on = SEG.get(ch, "")
        hh = h / 2
        g = t * 0.18                                     # gap between segments

        def hseg(cx, cy, length):
            x0, x1 = cx - length / 2, cx + length / 2
            return [(x0, cy), (x0 + t / 2, cy - t / 2), (x1 - t / 2, cy - t / 2),
                    (x1, cy), (x1 - t / 2, cy + t / 2), (x0 + t / 2, cy + t / 2)]

        def vseg(cx, cy, length):
            y0, y1 = cy - length / 2, cy + length / 2
            return [(cx, y0), (cx + t / 2, y0 + t / 2), (cx + t / 2, y1 - t / 2),
                    (cx, y1), (cx - t / 2, y1 - t / 2), (cx - t / 2, y0 + t / 2)]

        L = w - t - 2 * g
        V = hh - t / 2 - 2 * g
        segs = {
            "a": hseg(x + w / 2, y + t / 2, L),
            "g": hseg(x + w / 2, y + hh, L),
            "d": hseg(x + w / 2, y + h - t / 2, L),
            "f": vseg(x + t / 2, y + hh / 2 + t / 4, V),
            "b": vseg(x + w - t / 2, y + hh / 2 + t / 4, V),
            "e": vseg(x + t / 2, y + hh + hh / 2 - t / 4, V),
            "c": vseg(x + w - t / 2, y + hh + hh / 2 - t / 4, V),
        }
        base_y = y + h
        for name, pts in segs.items():
            pts = [(px + (base_y - py) * slant, py) for px, py in pts]   # italic lean
            if name in on and lit is not None:
                self.poly(lit, color, pts)
            elif ghost is not None:
                self.poly(ghost, ghost_color, pts)

    # ---------------- tach geometry ----------------
    def _curve(self, t):
        T = self.L["tach"]
        # rises steeply at first, flattens out toward redline
        return T["base"] - T["rise"] * (1 - (1 - t) ** 2.4)

    def _build_tach_geometry(self):
        T = self.L["tach"]
        x0, x1 = T["x0"], T["x1"]
        segs = []
        gap = 0.22 / SEGMENTS
        for i in range(SEGMENTS):
            ta, tb = i / SEGMENTS, (i + 1) / SEGMENTS
            pts = []
            for t in (ta + gap / 2, tb - gap / 2):
                top = self._curve(t)
                pts.append((x0 + (x1 - x0) * t, top, top + T["thick"] - T["taper"] * t))
            (xa, ya, ba), (xb, yb, bb) = pts
            segs.append([(xa, ya), (xb, yb), (xb, bb), (xa, ba)])
        return segs

    def seg_color(self, i, on):
        rpm_at = (i + 0.5) / SEGMENTS * TACH_MAX
        if rpm_at >= REDLINE:
            return self.c.RED if on else self.c.RED_GH
        if self.c.gradient and on:
            return _gradient(self.c.gradient, rpm_at / REDLINE)
        if self.c.gradient:
            return _mix(self.c.GHOST, _gradient(self.c.gradient, rpm_at / REDLINE), 0.12)
        return self.c.LIT if on else self.c.GHOST

    def _background(self, b):
        sw, sh = self.size
        if self.c.BG == self.c.BG2:
            b.fill(self.c.BG)
            return
        for y in range(sh):
            pygame.draw.line(b, _mix(self.c.BG, self.c.BG2, (y / sh) ** 1.6), (0, y), (sw, y))

    def _grid(self, base):
        x0, y0, x1, y1, hy, vx = self.L["grid"]
        b = pygame.Surface(self.size)
        b.fill((0, 0, 0))
        clip = pygame.Rect(*self.P(x0, y0), self.S(x1 - x0), self.S(y1 - y0))
        b.set_clip(clip)
        col = _mix(self.c.BG2, self.c.FRAME, 0.35)
        # rays to the vanishing point
        for k in range(-24, 25):
            self.lines(b, col, [(vx, hy), (vx + k * 60, y1 + 200)], 1)
        # horizontal lines, closer together toward the horizon
        for j in range(1, 14):
            y = hy + (y1 - hy) * (j / 13) ** 2.2
            self.lines(b, col, [(x0, y), (x1, y)], 1)
        self.lines(b, _mix(self.c.BG2, self.c.FRAME, 0.6), [(x0, hy), (x1, hy)], 2)
        b.set_clip(None)
        # keep the grid inside the tach frame
        mask = pygame.Surface(self.size)
        mask.fill((0, 0, 0))
        self.poly(mask, (255, 255, 255), self.L["frame_lines"][0])
        b.blit(mask, (0, 0), special_flags=pygame.BLEND_MULT)
        base.blit(b, (0, 0), special_flags=pygame.BLEND_ADD)

    def _brackets(self, surf):
        for x0, y0, x1, y1 in self.L.get("brackets", []):
            d, o = 14, 5
            for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                px, py = cx - sx * o, cy - sy * o
                self.lines(surf, self.c.ACCENT, [(px, py + sy * d), (px, py), (px + sx * d, py)], 3)

    def _tags(self, b, lit):
        if not getattr(self.c, "tags", True):
            return
        for txt, x, y in self.L.get("tags", []):
            img = self.font(11, bold=False).render(" ".join(txt), True, self.c.TAG)
            r = img.get_rect(center=self.P(x, y))
            pygame.draw.rect(b, self.c.BG, r.inflate(self.S(16), self.S(4)))
            pygame.draw.rect(lit, (0, 0, 0), r.inflate(self.S(16), self.S(4)))
            lit.blit(img, r)

    # ---------------- static layers ----------------
    def _draw_static(self):
        L = self.L
        b, lit = self.base, self.static_lit
        self._background(b)
        lit.fill((0, 0, 0))
        if self.c.grid and "grid" in L:
            self._grid(b)

        for x, y0, dy, n, ln0, dln, d in L["hatch"]:
            for i in range(n):
                y, ln = y0 + i * dy, ln0 - i * dln
                self.lines(b, self.c.HATCH, [(x, y), (x + d * ln, y)], 2)
        fsurf = lit if self.c.frame_glow else b
        for pts in L["frame_lines"]:
            self.lines(fsurf, self.c.FRAME, pts, 2)
        ch = getattr(self.c, "chamfer", 0)
        for x0, y0, x1, y1 in L["frame_boxes"]:
            self.poly(fsurf, self.c.FRAME, [(x0 + ch, y0), (x1, y0), (x1, y1 - ch), (x1 - ch, y1),
                                            (x0, y1), (x0, y0 + ch)], 2)
        if getattr(self.c, "odo_window", False) and "odo_window" in L:
            x0, y0, x1, y1 = L["odo_window"]
            pygame.draw.rect(fsurf, self.c.FRAME, pygame.Rect(*self.P(x0, y0), self.S(x1 - x0), self.S(y1 - y0)),
                             self.S(2), border_radius=self.S(6))
        if self.c.frame_glow and getattr(self.c, "brackets", True):
            self._brackets(lit)
        for x0, y0, x1, y1 in L["slots"]:
            self.poly(b, self.c.SLOT, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

        # ghost tach segments + red-zone outline
        red_start = int(SEGMENTS * REDLINE / TACH_MAX)
        for i, seg in enumerate(self._tach_geom):
            if getattr(self.c, "red_outline", False) and i >= red_start:
                self.poly(b, self.c.RED_GH, seg, 1)
            else:
                self.poly(b, self.seg_color(i, False), seg)
        red_start = int(SEGMENTS * REDLINE / TACH_MAX)
        top = [(s[0][0], s[0][1] - 6) for s in self._tach_geom[red_start:]]
        top.append((self._tach_geom[-1][1][0], self._tach_geom[-1][1][1] - 6))
        self.lines(lit, (150, 30, 20), top, 3)

        # rpm numbers
        T = L["tach"]
        for n in range(10):
            t = n / 9
            x = T["x0"] + (T["x1"] - T["x0"]) * t
            self.label(lit, str(n), x if n else x + 12, self._curve(t) - T["num_dy"], T["num_size"],
                       self.c.RED if n * 1000 >= REDLINE else self.c.LIT)
        x, y, sz = L["rpm_label"]
        self.label(lit, "x1000 r/min", x, y, sz, self.c.LIT, "midleft")

        x, y, sz = L["mph"];       self.label(lit, "MPH", x, y, sz, self.c.LIT, "bottomright")
        if not getattr(self.c, "tags", True):     # neon style labels the odometer with a HUD tag instead
            x, y, sz = L["odo_label"]; self.label(lit, "ODO", x, y, sz, self.c.LIT, "midleft")
            x, y, sz = L["mi_label"];  self.label(lit, "mi", x, y, sz, self.c.FRAME, "midright")

        # ghost indicators and digits
        self._arrow(b, *L["arrow_l"], -1, self.c.GHOST)
        self._arrow(b, *L["arrow_r"], +1, self.c.GHOST)
        self._highbeam(b, *L["high"], self.c.BLUE_GH)
        x, y, sz = L["srs"]; self.label(b, "SRS", x, y, sz, getattr(self.c, "RED_DIM", self.c.RED_GH))
        self._tags(b, lit)
        self._speed(None, b, "888")
        self._odo(None, b, "8888888")

    def _speed(self, lit, ghost, text):
        S = self.L["speed"]
        for i, ch in enumerate(text):
            self.seven(lit, ghost, S["x"] + i * S["dx"], S["y"], S["w"], S["h"], ch, self.c.LIT, self.c.GHOST)

    def _odo(self, lit, ghost, text):
        O = self.L["odo"]
        for i, ch in enumerate(text):
            last = i == 6
            x = O["x"] + i * O["dx"] + (4 if last else 0)
            self.seven(lit, ghost, x, O["y"], O["w"], O["h"], ch,
                       self.c.RED if last else self.c.LIT,
                       getattr(self.c, "RED_DIM", self.c.RED_GH) if last else self.c.GHOST, t=O["t"])

    def _arrow(self, surf, cx, cy, d, color):
        s = self.L["arrow_size"]
        pts = [(cx + d * s, cy), (cx, cy - s * 0.85), (cx, cy - s * 0.38),
               (cx - d * s, cy - s * 0.38), (cx - d * s, cy + s * 0.38),
               (cx, cy + s * 0.38), (cx, cy + s * 0.85)]
        self.poly(surf, color, pts)

    def _highbeam(self, surf, cx, cy, color):
        # headlamp outline + five beams
        pygame.draw.ellipse(surf, color, pygame.Rect(*self.P(cx - 6, cy - 22), self.S(44), self.S(44)), self.S(5))
        self.poly(surf, self.c.BG, [(cx - 8, cy - 26), (cx + 14, cy - 26), (cx + 14, cy + 26), (cx - 8, cy + 26)])
        self.lines(surf, color, [(cx + 14, cy - 20), (cx + 14, cy + 20)], 5)
        for i in range(5):
            y = cy - 18 + i * 9
            self.lines(surf, color, [(cx - 32, y), (cx - 6, y)], 4)

    # ---------------- per-frame ----------------
    def draw(self, s):
        L = self.L
        lit = self.static_lit.copy()

        n_on = min(SEGMENTS, int(round(s["rpm"] / TACH_MAX * SEGMENTS)))
        for i in range(n_on):
            self.poly(lit, self.seg_color(i, True), self._tach_geom[i])

        spd = f"{int(round(s['mph'])):3d}"[-3:]
        if self.c.shadow:
            S = L["speed"]
            for i, ch in enumerate(spd):
                self.seven(lit, None, S["x"] + i * S["dx"] + 5, S["y"] + 2, S["w"], S["h"], ch,
                           self.c.shadow, self.c.GHOST)
        self._speed(lit, None, spd)
        odo = s["odo"]
        self._odo(lit, None, f"{(odo // 10) % 1000000:06d}{odo % 10}")

        if s["left"]:
            self._arrow(lit, *L["arrow_l"], -1, self.c.LIT)
        if s["right"]:
            self._arrow(lit, *L["arrow_r"], +1, self.c.LIT)
        if s["high"]:
            self._highbeam(lit, *L["high"], self.c.BLUE)
        if s["srs"]:
            x, y, sz = L["srs"]; self.label(lit, "SRS", x, y, sz, self.c.RED)
        if s["age"] > 1.0:
            x, y, sz = L["nolink"]; self.label(lit, "NO LINK", x, y, sz, self.c.RED)

        # compose: base + lit + soft glow
        out = self.screen
        out.blit(self.base, (0, 0))
        out.blit(lit, (0, 0), special_flags=pygame.BLEND_ADD)
        if GLOW:
            w, h = self.size
            small = pygame.transform.smoothscale(lit, (max(1, w // 6), max(1, h // 6)))
            # tint/strength applied to the small image: ~30x cheaper than on the full frame
            small.fill(getattr(self.c, "GLOW_MUL", (150, 150, 150)), special_flags=pygame.BLEND_MULT)
            glow = pygame.transform.smoothscale(small, (w, h))
            out.blit(glow, (0, 0), special_flags=pygame.BLEND_ADD)
        if self.scan:
            out.blit(self.scan, (0, 0), special_flags=pygame.BLEND_MULT)
