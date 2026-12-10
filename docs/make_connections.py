#!/usr/bin/env python3
"""Generates connections.svg - port-to-port wire map, cluster to screen."""
import pathlib

W, H = 1800, 1475
out = []
def a(s): out.append(s)

INK = "#1d2330"; MUTED = "#6b7280"; GND = "#495057"
SIG = "#d9480f"; LOG = "#1971c2"; PWR = "#c92a2a"; CAB = "#7048e8"
FONT = "font-family='DejaVu Sans, Arial, sans-serif'"

def text(x, y, s, size=14, color=INK, anchor="start", weight="normal", italic=False):
    st = " font-style='italic'" if italic else ""
    a(f"<text x='{x}' y='{y}' {FONT} font-size='{size}' fill='{color}' text-anchor='{anchor}' font-weight='{weight}'{st}>{s}</text>")

def line(pts, color=INK, w=3, dash=None):
    d = " ".join(f"{x},{y}" for x, y in pts)
    ds = f" stroke-dasharray='{dash}'" if dash else ""
    a(f"<polyline points='{d}' fill='none' stroke='{color}' stroke-width='{w}' stroke-linejoin='round' stroke-linecap='round'{ds}/>")

def box(x, y, w, h, fill="white", stroke=INK, rx=10):
    a(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='{rx}' fill='{fill}' stroke='{stroke}' stroke-width='2'/>")

def term(x, y, color="#ffe066"):
    a(f"<rect x='{x-7}' y='{y-7}' width='14' height='14' rx='2' fill='{color}' stroke='{INK}' stroke-width='1.5'/>")

def badge(x, y, n, color):
    a(f"<circle cx='{x}' cy='{y}' r='12' fill='white' stroke='{color}' stroke-width='2.5'/>")
    text(x, y + 5, str(n), 12, color, "middle", "bold")

def ground(x, y):
    line([(x, y), (x, y + 8)], GND, 2)
    for i, hw in enumerate((12, 8, 4)):
        line([(x - hw, y + 8 + i * 5), (x + hw, y + 8 + i * 5)], GND, 2)

def port(x, y, w, h, label, fill="#adb5bd", lx=None, anchor="middle", ly=None):
    a(f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='3' fill='{fill}' stroke='{INK}' stroke-width='1.5'/>")
    text(lx if lx is not None else x + w / 2, ly if ly is not None else y - 6, label, 11, INK, anchor, "bold")

a(f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{H}' viewBox='0 0 {W} {H}'>")
a(f"<rect width='{W}' height='{H}' fill='white'/>")
text(40, 48, "Prelude Dash — Connection Map (cluster to screen)", 28, INK, weight="bold")
text(40, 76, "Every wire is numbered; the numbers match the wire list at the bottom. "
     "Cluster pins/colors are from the 1994 Prelude Si diagram (main gauge plugs A, B, C) — confirm on your 1992 with a multimeter.", 14, MUTED)

# ---------------- columns ----------------
CL_X, CL_W = 40, 280          # cluster connector
PB_X, PB_W = 470, 270         # protection board
NA_X, NA_W = 860, 180         # Arduino Nano
PI_X, PI_W = 1150, 240        # Raspberry Pi
SC_X, SC_W = 1500, 270        # Screen

J1_Y = [190 + i * 42 for i in range(10)]
J2_Y = [205 + i * 47 for i in range(8)]

# ---------------- cluster ----------------
box(CL_X, 120, CL_W, 440, "#fff4e6")
text(CL_X + CL_W / 2, 146, "Gauge cluster harness", 16, INK, "middle", "bold")
text(CL_X + CL_W / 2, 164, "(plugs into back of cluster)", 11, MUTED, "middle", italic=True)
cl_rows = [("Tach", "B3", "BLU"), ("VSS (speed)", "A4", "ORG"), ("Left turn", "B9", "GRN/BLU"),
           ("Right turn", "B10", "GRN/YEL"), ("High beam +", "B8", "RED/YEL"),
           ("High beam −", "B7", "RED/BLU"), ("SRS +12 V", "C1", "YEL"), ("SRS signal", "C3", "BLU"),
           ("Dash lights", "B1", "RED/BLK")]
for i, (name, pin, col) in enumerate(cl_rows):
    y = J1_Y[i]
    text(CL_X + 16, y + 5, name, 13, INK, weight="bold")
    text(CL_X + 150, y + 5, pin, 13, SIG, weight="bold")
    text(CL_X + CL_W - 16, y + 5, col, 12, MUTED, "end")
    term(CL_X + CL_W, y, "white")
# chassis ground
gy = J1_Y[9]
ground(CL_X + CL_W - 40, gy + 8)
line([(CL_X + CL_W - 40, gy + 8), (CL_X + CL_W - 40, gy)], GND, 3)
text(CL_X + 16, gy + 5, "Chassis ground", 13, INK, weight="bold")
text(CL_X + 16, gy + 22, "(ring terminal, bare metal)", 11, MUTED)

# ---------------- protection board ----------------
box(PB_X, 120, PB_W, 540, "#fff9db")
text(PB_X + PB_W / 2, 146, "Protection board", 16, INK, "middle", "bold")
text(PB_X + PB_W / 2, 164, "(perfboard, 7 × PC817 circuits)", 11, MUTED, "middle", italic=True)
j1 = ["TACH", "VSS", "LEFT", "RIGHT", "HIGH+", "HIGH−", "SRS+", "SRS−", "LIGHTS", "GND car"]
for i, n in enumerate(j1):
    y = J1_Y[i]
    term(PB_X, y)
    text(PB_X + 14, y + 5, f"J1-{i+1} {n}", 12, INK)
j2 = ["TACH", "VSS", "LEFT", "RIGHT", "HIGH", "SRS", "LIGHTS", "GND logic"]
for i, n in enumerate(j2):
    y = J2_Y[i]
    term(PB_X + PB_W, y)
    text(PB_X + PB_W - 14, y + 5, f"{n} J2-{i+1}", 12, INK, "end")
text(PB_X + PB_W / 2, 636, "J1 = screw terminal (car side)", 11, MUTED, "middle")
text(PB_X + PB_W / 2, 652, "J2 = pin header (logic side)", 11, MUTED, "middle")
line([(PB_X + PB_W / 2, 180), (PB_X + PB_W / 2, 615)], MUTED, 1.5, "5 6")

# cluster -> J1 wires (1-10)
for i in range(10):
    y = J1_Y[i]
    color = GND if i == 9 else SIG
    x0 = CL_X + CL_W + 7 if i < 9 else CL_X + CL_W - 40
    line([(x0, y), (PB_X - 7, y)], color)
    badge((CL_X + CL_W + PB_X) / 2 + 20, y, i + 1, color)

# ---------------- Arduino Nano ----------------
box(NA_X, 150, NA_W, 450, "#0b7285")
text(NA_X + NA_W / 2, 400, "Arduino", 20, "white", "middle", "bold")
text(NA_X + NA_W / 2, 424, "Nano", 20, "white", "middle", "bold")
pins = ["D2", "D3", "D4", "D5", "D6", "D7", "D8", "GND"]
for i, p in enumerate(pins):
    y = J2_Y[i]
    term(NA_X, y)
    text(NA_X + 14, y + 5, p, 12, "white", weight="bold")
    color = GND if i == 7 else LOG
    line([(PB_X + PB_W + 7, y), (NA_X - 7, y)], color)
    badge((PB_X + PB_W + NA_X) / 2, y, 11 + i, color)
# Nano USB port
NUSB_Y = 470
port(NA_X + NA_W - 4, NUSB_Y - 12, 22, 24, "", "#ced4da")
text(NA_X + NA_W - 10, NUSB_Y + 4, "USB", 11, "white", "end", "bold")
text(NA_X + NA_W - 10, NUSB_Y + 20, "(mini-B or USB-C,", 9, "#c5f6fa", "end")
text(NA_X + NA_W - 10, NUSB_Y + 32, "depends on board)", 9, "#c5f6fa", "end")

# ---------------- Raspberry Pi ----------------
box(PI_X, 230, PI_W, 270, "#2f9e44")
text(PI_X + PI_W / 2, 350, "Raspberry Pi", 20, "white", "middle", "bold")
text(PI_X + PI_W / 2, 372, "(Pi 4 shown)", 11, "#d3f9d8", "middle")
port(PI_X - 18, NUSB_Y - 14, 22, 28, "")
text(PI_X + 10, NUSB_Y + 5, "USB-A", 12, "white", weight="bold")
HDMI_Y, SUSB_Y = 290, 420
port(PI_X + PI_W - 4, HDMI_Y - 9, 20, 18, "")
text(PI_X + PI_W - 10, HDMI_Y + 5, "micro-HDMI 0", 12, "white", "end", "bold")
PWR_X = PI_X + PI_W / 2
port(PWR_X - 14, 496, 28, 14, "")
text(PWR_X, 488, "USB-C power", 12, "white", "middle", "bold")

# Nano -> Pi USB (16)
line([(NA_X + NA_W + 18, NUSB_Y), (PI_X - 18, NUSB_Y)], CAB, 6)
badge((NA_X + NA_W + PI_X) / 2, NUSB_Y, 19, CAB)
text((NA_X + NA_W + PI_X) / 2, NUSB_Y - 20, "USB cable", 11, CAB, "middle", "bold")

# ---------------- Screen ----------------
box(SC_X, 230, SC_W, 270, "#212529")
a(f"<rect x='{SC_X+110}' y='246' width='{SC_W-126}' height='238' rx='4' fill='#0b0d12'/>")
for i in range(18):
    y = 470 - i * 12
    w = 10 + i * 1.6
    a(f"<rect x='{SC_X+130}' y='{y}' width='{w}' height='9' fill='{'#3cf5cd' if i < 12 else '#5c1a12'}'/>")
text(SC_X + 220, 300, "72", 26, "#3cf5cd", "middle", "bold")
text(SC_X + SC_W / 2, 206, "Waveshare 11.9\" HDMI LCD", 13, INK, "middle", "bold")
text(SC_X + SC_W / 2, 222, "320 × 1480 panel, mounted sideways", 11, MUTED, "middle")
port(SC_X - 16, HDMI_Y - 10, 20, 20, "")
text(SC_X + 12, HDMI_Y + 5, "HDMI", 12, "white", weight="bold")
port(SC_X - 16, SUSB_Y - 12, 20, 24, "")
text(SC_X + 12, SUSB_Y + 5, "USB", 12, "white", weight="bold")
text(SC_X + 12, SUSB_Y + 21, "(power)", 10, "#adb5bd")

line([(PI_X + PI_W + 16, HDMI_Y), (SC_X - 16, HDMI_Y)], CAB, 6)
badge((PI_X + PI_W + SC_X) / 2, HDMI_Y, 20, CAB)
text((PI_X + PI_W + SC_X) / 2, HDMI_Y - 20, "HDMI", 11, CAB, "middle", "bold")
text(1770, 524, "Brightness: ON/OFF button on the back", 11, MUTED, "end", italic=True)
text(1770, 540, "of the screen (long-press).", 11, MUTED, "end", italic=True)

# ---------------- Power ----------------
PY = 730
box(40, PY - 30, 1730, 180, "#fff5f5", "#ffc9c9")
text(56, PY - 6, "POWER", 14, PWR, weight="bold")
box(470, PY + 10, 270, 80)
text(605, PY + 42, "Fuse box: ACC/IGN slot", 14, INK, "middle", "bold")
text(605, PY + 62, "fuse tap + 3 A inline fuse", 12, MUTED, "middle")
box(PI_X, PY + 10, PI_W, 80)
text(PWR_X, PY + 42, "12 V → 5 V buck (5 A)", 14, INK, "middle", "bold")
text(PWR_X, PY + 62, "two 5 V outputs: Pi + screen", 12, MUTED, "middle")
line([(740, PY + 40), (PI_X, PY + 40)], PWR, 4)
badge(970, PY + 40, 22, PWR)
text(970, PY + 24, "+12 V switched", 11, PWR, "middle", "bold")
# buck ground
line([(PI_X + 30, PY + 90), (PI_X + 30, PY + 104)], GND, 3)
ground(PI_X + 30, PY + 104)
badge(PI_X - 4, PY + 100, 23, GND)
text(PI_X + 50, PY + 122, "chassis ground", 11, MUTED)
# buck out -> screen USB (21)
SX = (PI_X + PI_W + SC_X) / 2
line([(PI_X + PI_W, PY + 50), (SX, PY + 50), (SX, SUSB_Y), (SC_X - 16, SUSB_Y)], PWR, 4)
badge(SX, SUSB_Y + 60, 21, PWR)
text(SX + 10, PY + 42, "+5 V via USB pigtail", 11, PWR, weight="bold")
# buck out -> Pi USB-C
line([(PWR_X, PY + 10), (PWR_X, 510)], PWR, 4)
badge(PWR_X + 24, 600, 24, PWR)
text(PWR_X - 14, 640, "+5 V via USB-C pigtail", 11, PWR, "end", "bold")

# ---------------- Wire list ----------------
TY = 950
text(40, TY - 14, "Wire list", 20, INK, weight="bold")
wires = [
    (1, "Cluster B3 · BLU (tach)", "Board J1-1 TACH", "22 AWG", "From ignition module; ~27 Hz at idle"),
    (2, "Cluster A4 · ORG (VSS)", "Board J1-2 VSS", "22 AWG", "Speed sensor pulses"),
    (3, "Cluster B9 · GRN/BLU", "Board J1-3 LEFT", "22 AWG", "+12 V when flashing"),
    (4, "Cluster B10 · GRN/YEL", "Board J1-4 RIGHT", "22 AWG", "+12 V when flashing"),
    (5, "Cluster B8 · RED/YEL", "Board J1-5 HIGH+", "22 AWG", "High beam lamp, + side"),
    (6, "Cluster B7 · RED/BLU", "Board J1-6 HIGH−", "22 AWG", "High beam lamp, − side"),
    (7, "Cluster C1 · YEL", "Board J1-7 SRS+", "22 AWG", "+12 V in ON; 10 kΩ on board"),
    (8, "Cluster C3 · BLU", "Board J1-8 SRS−", "22 AWG", "From SRS unit; at cluster plug only"),
    (9, "Cluster B1 · RED/BLK", "Board J1-9 LIGHTS", "22 AWG", "+12 V with parking/headlights"),
    (10, "Chassis ground", "Board J1-10 GND car", "18 AWG", "Ring terminal on bare metal"),
    (11, "Board J2-1 TACH", "Nano D2", "Dupont", "Interrupt pin"),
    (12, "Board J2-2 VSS", "Nano D3", "Dupont", "Interrupt pin"),
    (13, "Board J2-3 LEFT", "Nano D4", "Dupont", ""),
    (14, "Board J2-4 RIGHT", "Nano D5", "Dupont", ""),
    (15, "Board J2-5 HIGH", "Nano D6", "Dupont", ""),
    (16, "Board J2-6 SRS", "Nano D7", "Dupont", ""),
    (17, "Board J2-7 LIGHTS", "Nano D8", "Dupont", "Night dimming"),
    (18, "Board J2-8 GND logic", "Nano GND", "Dupont", "Optocoupler emitters"),
    (19, "Nano USB", "Pi USB-A", "USB cable", "Data + powers the Nano"),
    (20, "Pi micro-HDMI 0", "Screen HDMI", "HDMI cable", "Pi port 0, next to USB-C"),
    (21, "Buck 5 V (2nd output)", "Screen USB", "USB pigtail", "Screen power; touch not needed"),
    (22, "Fuse tap (ACC/IGN)", "Buck IN+", "18 AWG", "3 A inline fuse near the tap"),
    (23, "Chassis ground", "Buck IN−", "18 AWG", "Same ground point as wire 10"),
    (24, "Buck OUT+ / OUT−", "Pi USB-C", "USB-C pigtail", "Set buck to 5.1 V before connecting"),
]
cols = [(0, "#"), (40, "From"), (255, "To"), (440, "Wire"), (545, "Notes")]
half = 12
for side in range(2):
    x0 = 40 + side * 875
    a(f"<rect x='{x0}' y='{TY}' width='855' height='30' fill='{INK}'/>")
    for cx, h in cols:
        text(x0 + 10 + cx, TY + 20, h, 13, "white", weight="bold")
    rows = wires[side * half:(side + 1) * half]
    for r, (n, fr, to, wg, note) in enumerate(rows):
        y = TY + 30 + r * 36
        a(f"<rect x='{x0}' y='{y}' width='855' height='36' fill='{'#f8f9fa' if r % 2 else 'white'}' stroke='#e9ecef'/>")
        color = PWR if n in (21, 22, 24) else GND if n in (10, 18, 23) else CAB if n in (19, 20) else SIG if n <= 9 else LOG
        badge(x0 + 22, y + 18, n, color)
        text(x0 + 50, y + 23, fr, 12)
        text(x0 + 265, y + 23, to, 12, INK, weight="bold")
        text(x0 + 450, y + 23, wg, 12, MUTED)
        text(x0 + 555, y + 23, note, 11, MUTED)

# legend
LY = H - 20
items = [(SIG, "car signal (12 V side)"), (LOG, "logic signal (5 V side)"), (GND, "ground"),
         (PWR, "power"), (CAB, "off-the-shelf cable")]
x = 40
for col, lbl in items:
    line([(x, LY - 4), (x + 30, LY - 4)], col, 5)
    text(x + 38, LY, lbl, 12, MUTED)
    x += 250

a("</svg>")
p = pathlib.Path(__file__).with_name("connections.svg")
p.write_text("\n".join(out), encoding="utf-8")
print("wrote", p)
