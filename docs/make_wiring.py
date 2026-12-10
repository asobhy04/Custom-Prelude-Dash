#!/usr/bin/env python3
"""Generates wiring.svg - the full wiring diagram for the Prelude dash."""

W, H = 1700, 1260
out = []
def a(s): out.append(s)

INK = "#1d2330"; MUTED = "#6b7280"; GND = "#4b5563"
SIG = "#d9480f"   # car-side signal wiring
LOG = "#1971c2"   # logic-side (5 V) wiring
PWR = "#c92a2a"   # +12 V / +5 V power
FONT = "font-family='DejaVu Sans, Arial, sans-serif'"

def text(x, y, s, size=15, color=INK, anchor="start", weight="normal", italic=False):
    st = " font-style='italic'" if italic else ""
    a(f"<text x='{x}' y='{y}' {FONT} font-size='{size}' fill='{color}' text-anchor='{anchor}' font-weight='{weight}'{st}>{s}</text>")

def line(pts, color=INK, w=2.5, dash=None):
    d = " ".join(f"{x},{y}" for x, y in pts)
    ds = f" stroke-dasharray='{dash}'" if dash else ""
    a(f"<polyline points='{d}' fill='none' stroke='{color}' stroke-width='{w}' stroke-linejoin='round'{ds}/>")

def dot(x, y, color=INK): a(f"<circle cx='{x}' cy='{y}' r='4.5' fill='{color}'/>")

def resistor(x1, x2, y, label, color=SIG):
    # horizontal zig-zag between x1 and x2
    n = 6; seg = (x2 - x1 - 20) / n
    pts = [(x1, y), (x1 + 10, y)]
    for i in range(n):
        pts.append((x1 + 10 + seg * (i + 0.5), y + (-9 if i % 2 == 0 else 9)))
    pts += [(x2 - 10, y), (x2, y)]
    line(pts, color)
    text((x1 + x2) / 2, y - 16, label, 13, INK, "middle", "bold")

def diode_vert(x, ytop, ybot, label, zener=False, color=INK):
    # cathode at top (bar at top), anode at bottom; triangle points up
    mid = (ytop + ybot) / 2
    line([(x, ytop), (x, mid - 9)], color)
    line([(x, mid + 9), (x, ybot)], color)
    a(f"<polygon points='{x-9},{mid+9} {x+9},{mid+9} {x},{mid-9}' fill='white' stroke='{color}' stroke-width='2.2'/>")
    if zener:
        line([(x - 13, mid - 13), (x - 9, mid - 9), (x + 9, mid - 9), (x + 13, mid - 5)], color, 2.2)
    else:
        line([(x - 9, mid - 9), (x + 9, mid - 9)], color, 2.2)
    text(x + 14, mid + 5, label, 11, MUTED, "start") if not zener else text(x - 16, mid + 5, label, 11, MUTED, "end")

def ground(x, y, color=GND):
    line([(x, y), (x, y + 8)], color, 2)
    for i, half in enumerate((12, 8, 4)):
        line([(x - half, y + 8 + i * 5), (x + half, y + 8 + i * 5)], color, 2)

def opto(x, y, idx):
    # PC817 body; pins: 1 (x, y-20) 2 (x, y+20) 4 (x+130, y-20) 3 (x+130, y+20)
    a(f"<rect x='{x}' y='{y-46}' width='130' height='92' rx='6' fill='#f8f9fb' stroke='{INK}' stroke-width='2'/>")
    text(x + 65, y - 52, f"PC817 #{idx}", 12, MUTED, "middle")
    for px, py, n in ((x, y - 20, 1), (x, y + 20, 2), (x + 130, y - 20, 4), (x + 130, y + 20, 3)):
        text(px + (9 if px == x else -9), py + 4, str(n), 10, MUTED, "start" if px == x else "end")
    # LED, anode at top
    lx = x + 34
    line([(x, y - 20), (lx, y - 20), (lx, y - 10)], INK, 2)
    a(f"<polygon points='{lx-9},{y-10} {lx+9},{y-10} {lx},{y+6}' fill='{INK}'/>")
    line([(lx - 9, y + 6), (lx + 9, y + 6)], INK, 2)
    line([(lx, y + 6), (lx, y + 20), (x, y + 20)], INK, 2)
    # light arrows
    for dy in (-6, 6):
        line([(lx + 16, y + dy - 2), (lx + 38, y + dy - 2)], "#f59f00", 2)
        a(f"<polygon points='{lx+38},{y+dy-6} {lx+46},{y+dy-2} {lx+38},{y+dy+2}' fill='#f59f00'/>")
    # phototransistor
    tx = x + 92
    line([(tx, y - 16), (tx, y + 16)], INK, 3)
    line([(tx, y - 7), (x + 130, y - 20)], INK, 2)
    line([(tx, y + 7), (x + 130, y + 20)], INK, 2)
    a(f"<polygon points='{x+118},{y+13} {x+128},{y+20} {x+116},{y+21}' fill='{INK}'/>")

# ---------------------------------------------------------------- canvas
a(f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>")
a(f"<rect width='{W}' height='{H}' fill='white'/>")
text(40, 48, "1992 Prelude Si Digital Dash — Wiring Diagram", 28, INK, weight="bold")
text(40, 76, "Pins and wire colors (e.g. B3 · BLU) are from the 1994 Prelude Si factory diagram: main gauge connectors A, B, C. "
     "Confirm each one on your 1992 with a multimeter.", 14, MUTED)

# zones
a(f"<rect x='30' y='100' width='690' height='910' rx='10' fill='#fff4e6' stroke='#ffd8a8'/>")
a(f"<rect x='720' y='100' width='950' height='910' rx='10' fill='#e7f5ff' stroke='#a5d8ff'/>")
text(46, 124, "CAR SIDE  (12–14.4 V, spikes)", 14, SIG, weight="bold")
text(1654, 124, "LOGIC SIDE  (5 V)", 14, LOG, "end", "bold")

# harness block
a(f"<rect x='50' y='140' width='190' height='840' rx='8' fill='white' stroke='{INK}' stroke-width='2'/>")
text(145, 164, "Cluster harness", 15, INK, "middle", "bold")
text(145, 182, "(main gauge plugs", 12, MUTED, "middle", italic=True)
text(145, 196, "A, B, C)", 12, MUTED, "middle", italic=True)

rows = [
    # name, top wire, bottom wire (None = chassis ground), resistor, pin, special
    ("Tach",        "B3 · BLU",      None,            "10 kΩ ½ W", "D2", "tach"),
    ("VSS (speed)", "A4 · ORG",      None,            "1 kΩ",      "D3", None),
    ("Left turn",   "B9 · GRN/BLU",  None,            "2.2 kΩ",    "D4", None),
    ("Right turn",  "B10 · GRN/YEL", None,            "2.2 kΩ",    "D5", None),
    ("High beam",   "B8 · RED/YEL",  "B7 · RED/BLU",  "2.2 kΩ",    "D6", None),
    ("SRS",         "C1 · YEL",      "C3 · BLU",      "10 kΩ",     "D7", None),
    ("Dash lights", "B1 · RED/BLK",  None,            "2.2 kΩ",    "D8", None),
]
row_note = {
    "Tach": "from ignition module",
    "VSS (speed)": "speed sensor pulses",
    "Left turn": "+12 V when flashing",
    "Right turn": "+12 V when flashing",
    "Dash lights": "+12 V, parking/headlights on",
}
Y0, DY = 262, 108
OX = 540             # opto left edge
NODE = 420           # node where protection parts attach
ARD_X = 1010         # Arduino left edge
GBUS = 940           # logic ground bus x

for i, (name, topw, botw, res, pin, special) in enumerate(rows):
    y = Y0 + i * DY
    top, bot = y - 20, y + 20
    # harness terminals
    if botw:
        text(62, top - 22, name, 14, INK, weight="bold")
        text(62, top + 5, "+ " + topw, 12, SIG, weight="bold")
        text(62, bot + 5, "− " + botw, 12, SIG, weight="bold")
    else:
        text(62, top - 22, name, 14, INK, weight="bold")
        text(62, top + 5, topw, 12, SIG, weight="bold")
        text(62, top + 21, row_note.get(name, ""), 11, MUTED)
    a(f"<circle cx='240' cy='{top}' r='5' fill='white' stroke='{INK}' stroke-width='2'/>")
    # signal path: harness -> resistor -> node -> opto pin 1
    line([(245, top), (290, top)], SIG)
    resistor(290, 380, top, res)
    line([(380, top), (OX, top)], SIG)
    dot(NODE + 30, top, SIG)
    # return path
    line([(OX, bot), (NODE + 30, bot)], SIG)
    dot(NODE + 30, bot, SIG)
    if botw:
        line([(NODE + 30, bot), (245, bot)], SIG)
        a(f"<circle cx='240' cy='{bot}' r='5' fill='white' stroke='{INK}' stroke-width='2'/>")
    else:
        line([(NODE + 30, bot), (NODE - 10, bot), (NODE - 10, bot + 6)], GND, 2.5)
        ground(NODE - 10, bot + 6)
        text(NODE - 26, bot + 26, "chassis GND", 10, MUTED, "end")
    # reverse protection diode across LED
    diode_vert(NODE + 30, top, bot, "1N4148")
    if special == "tach":
        # zener from signal node to ground, before the diode
        zx = NODE - 40
        dot(zx, top, SIG)
        diode_vert(zx, top, bot - 2, "15 V", zener=True)
        line([(zx, bot - 2), (zx, bot), (NODE - 10, bot)], GND, 2.5)
    # optocoupler
    opto(OX, y, i + 1)
    # logic side
    line([(OX + 130, top), (ARD_X, top)], LOG)
    line([(OX + 130, bot), (GBUS, bot)], GND)
    dot(GBUS, bot, GND)
    text(ARD_X - 8, top - 6, pin, 13, LOG, "end", "bold")

# isolation boundary
line([(OX + 65, 210), (OX + 65, 980)], MUTED, 1.5, "6 6")
text(OX + 65, 998, "isolation barrier (inside optocouplers)", 11, MUTED, "middle", italic=True)

# ground bus to Arduino GND
gy = Y0 + 5 * DY + 20
line([(GBUS, Y0 + 20), (GBUS, 960), (ARD_X, 960)], GND)
text(ARD_X - 8, 954, "GND", 13, GND, "end", "bold")

# Arduino Nano
a(f"<rect x='{ARD_X}' y='190' width='180' height='800' rx='10' fill='#0b7285' stroke='{INK}' stroke-width='2'/>")
text(ARD_X + 90, 480, "Arduino", 22, "white", "middle", "bold")
text(ARD_X + 90, 506, "Nano", 22, "white", "middle", "bold")
text(ARD_X + 90, 536, "INPUT_PULLUP", 12, "#c5f6fa", "middle")
text(ARD_X + 90, 552, "LOW = signal active", 12, "#c5f6fa", "middle")
for i, (_, _, _, _, pin, _) in enumerate(rows):
    y = Y0 + i * DY - 20
    a(f"<rect x='{ARD_X-6}' y='{y-6}' width='12' height='12' fill='#ffe066' stroke='{INK}'/>")
    text(ARD_X + 14, y + 5, pin + (" (INT0)" if pin == "D2" else " (INT1)" if pin == "D3" else ""), 12, "white")
a(f"<rect x='{ARD_X-6}' y='954' width='12' height='12' fill='#ffe066' stroke='{INK}'/>")
text(ARD_X + 14, 965, "GND", 12, "white")
# USB port
a(f"<rect x='{ARD_X+168}' y='460' width='26' height='40' rx='3' fill='#adb5bd' stroke='{INK}'/>")

# Raspberry Pi
PX, PY = 1330, 420
a(f"<rect x='{PX}' y='{PY}' width='230' height='150' rx='10' fill='#2f9e44' stroke='{INK}' stroke-width='2'/>")
text(PX + 115, PY + 62, "Raspberry Pi", 20, "white", "middle", "bold")
text(PX + 115, PY + 86, "read-only SD card", 12, "#d3f9d8", "middle")
text(PX + 115, PY + 104, "runs dash.py", 12, "#d3f9d8", "middle")
line([(ARD_X + 194, 480), (PX, 480)], LOG, 5)
text((ARD_X + 194 + PX) / 2, 470, "USB cable", 13, LOG, "middle", "bold")
text((ARD_X + 194 + PX) / 2 + 6, 500, "data + 5 V", 11, MUTED, "middle")

# LCD (Waveshare 11.9", mounted sideways)
LX, LY_, LW, LH = PX - 90, 200, 410, 96
a(f"<rect x='{LX}' y='{LY_}' width='{LW}' height='{LH}' rx='8' fill='{INK}' stroke='{INK}' stroke-width='2'/>")
a(f"<rect x='{LX+10}' y='{LY_+10}' width='{LW-20}' height='{LH-20}' rx='4' fill='#0b0d12'/>")
for i in range(24):
    x = LX + 40 + i * 8
    hgt = 8 + i * 1.2
    a(f"<rect x='{x}' y='{LY_+LH-22-hgt}' width='6' height='{hgt}' fill='{'#3cf5cd' if i < 16 else '#5c1a12'}'/>")
text(LX + 300, LY_ + 62, "72", 30, "#3cf5cd", "middle", "bold")
text(LX + LW / 2, LY_ - 10, "Waveshare 11.9\" LCD (1480 × 320, sideways)", 13, INK, "middle", "bold")
line([(PX + 115, LY_ + LH), (PX + 115, PY)], LOG, 5)
text(PX + 125, 380, "micro-HDMI → HDMI", 12, LOG)

# ---------------------------------------------------------------- power
a(f"<rect x='30' y='1030' width='1640' height='210' rx='10' fill='#fff5f5' stroke='#ffc9c9'/>")
text(46, 1056, "POWER", 14, PWR, weight="bold")
boxes = [
    (90,   "Fuse box",        "ACC / IGN circuit", "(key-switched)"),
    (420,  "Fuse tap",        "+ 3 A inline fuse", ""),
    (750,  "12 V → 5 V buck", "5 A, automotive-grade", "(Pi + screen)"),
]
by = 1085
for bx, t1, t2, t3 in boxes:
    a(f"<rect x='{bx}' y='{by}' width='210' height='90' rx='8' fill='white' stroke='{INK}' stroke-width='2'/>")
    text(bx + 105, by + 32, t1, 16, INK, "middle", "bold")
    text(bx + 105, by + 54, t2, 12, MUTED, "middle")
    text(bx + 105, by + 70, t3, 12, MUTED, "middle")
line([(300, by + 30), (420, by + 30)], PWR, 4)
text(360, by + 22, "+12 V", 12, PWR, "middle", "bold")
line([(630, by + 30), (750, by + 30)], PWR, 4)
text(690, by + 22, "+12 V", 12, PWR, "middle", "bold")
# buck -> pi
line([(960, by + 30), (PX + 115, by + 30), (PX + 115, PY + 150)], PWR, 4)
text(1150, by + 22, "+5 V  →  Pi USB-C power  +  screen USB power", 12, PWR, "middle", "bold")
# buck ground
line([(855, by + 90), (855, by + 110)], GND, 3)
ground(855, by + 110 - 8 + 8)
text(880, by + 128, "chassis GND (same point as opto grounds)", 11, MUTED)
# fuse symbol on tap


text(PX + 340, 1080, "", 10)
a("</svg>")

import pathlib
p = pathlib.Path(__file__).with_name("wiring.svg")
p.write_text("\n".join(out), encoding="utf-8")
print("wrote", p)
