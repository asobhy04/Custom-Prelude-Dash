# Prelude Si Digital Dash

A digital dash for a 1992 Honda Prelude Si. An Arduino reads the cluster signals and keeps the odometer. A read-only Raspberry Pi draws the gauges on an LCD.

```
 Car harness ──► signal conditioning ──► Arduino Nano ──USB──► Raspberry Pi ──HDMI──► 11.9" LCD
 (tach, VSS,      (optocouplers,          counts pulses,        draws gauges,
  turn L/R,        protect the 5V          keeps odometer        stores nothing
  high beam, SRS)  Arduino from 12V)       in EEPROM             (read-only SD)
```

The screen shows the speedometer, tachometer, odometer, left and right turn signals, high beam, and SRS light.

## Files

| File | What it is |
|---|---|
| `arduino/prelude_cluster/prelude_cluster.ino` | Arduino firmware |
| `pi/dash.py` | Display program for the Pi (Python + pygame) |
| `pi/prelude-dash.service` | Starts the dash automatically at boot |
| `preview_vfd.png` | Default screen (80s digital-cluster style), as it looks on the Waveshare 11.9" |
| `preview_vfd_redline.png` | Same screen near redline with the right signal and SRS light on |
| `preview_vfd_night.png` | Same screen dimmed with the lights on |
| `preview_neon.png` | Synthwave style (`--theme neon`) |
| `preview_classic.png` | Default style on a taller screen (1280×400) |
| `preview_modern.png` | Optional round-gauge screen (`--theme modern`) |
| `pi/theme_retro.py` | Drawing code for the vfd and neon screens |
| `pi/fonts/` | Orbitron typeface for the neon style (SIL Open Font License, see `OFL.txt`) |
| `docs/wiring.png` / `docs/wiring.svg` | Full wiring diagram (regenerate with `docs/make_wiring.py`) |
| `docs/connections.png` / `docs/connections.svg` | Port-to-port connection map with numbered wire list (regenerate with `docs/make_connections.py`) |

---

## 1. Parts

- Arduino Nano (or Uno). 5 V, ATmega328P.
- Raspberry Pi 3B+, 4, or 5.
- Screen: **Waveshare 11.9" HDMI LCD** (320×1480, used sideways as 1480×320). The code is set up for it by default. Other screens work with `--size` and `--rotate`.
- Micro-HDMI to HDMI cable (Pi 4/5), and a USB pigtail to power the screen.
- 7 × PC817 optocouplers. One per signal.
- 7 × 1N4148 diodes for reverse-voltage protection.
- Resistors:
  - 4 × 2.2 kΩ (left turn, right turn, high beam, dash lights)
  - 1 × 1 kΩ (VSS)
  - 1 × 10 kΩ ¼ W (SRS)
  - 1 × 10 kΩ ½ W or bigger (tach)
- 1 × 15 V zener diode, 1N4744A or similar, for tach.
- 12 V→5 V buck converter rated **5 A**, automotive-grade. It powers the Pi and the screen; the Pi powers the Arduino over USB.
- Fuse tap and an inline 3 A fuse for the dash power feed.
- Perfboard, 10-position screw terminal, 8-pin header, a small project box, Posi-Taps or solder and heat-shrink.

---

## 2. Cluster wires

These come from the **1994 Prelude Si** factory diagram ("Sub Gauge Assembly Wiring Diagram, without Electro-Luminescent Gauges" and "Instrument Illumination"). The main gauge assembly has three plugs: **A**, **B** and **C**. 1992–1996 Preludes share the same generation, so a 1992 Si should match, but **confirm each wire with a multimeter before connecting anything.** If a color or pin doesn't match, stop and re-check rather than guessing.

Probe the **harness side** of the plugs with the cluster unplugged.

| Signal | Plug-pin · color | What it is | How to confirm |
|---|---|---|---|
| **Tach** | B3 · BLU | Signal from the ignition control module (in the distributor). The same BLU wire goes to the tach test connector, right side of the engine bay. | Engine idling, meter on Hz: ~27 Hz (800 rpm × 2 ÷ 60) |
| **VSS (speed)** | A4 · ORG | Vehicle speed sensor, right side of transmission (sensor pin 3). Also feeds the ECU and cruise control. | Key ON, roll the car slowly: toggles 0 V ↔ ~5–12 V |
| **Left turn** | B9 · GRN/BLU | +12 V when the left signal flashes | Signal on: flashes 0 ↔ 12 V to ground |
| **Right turn** | B10 · GRN/YEL | +12 V when the right signal flashes | Same, right side |
| **High beam +** | B8 · RED/YEL | High-beam feed (+ side of the indicator) | Headlights on, brights on: ~12 V between B8 and B7 |
| **High beam −** | B7 · RED/BLU | Headlight ground return through the headlight switch (− side) | 0 V between B8 and B7 with brights off |
| **SRS +12 V** | C1 · YEL | Ignition power to the cluster's SRS lamp circuit | ~12 V to ground, key ON |
| **SRS signal** | C3 · BLU | Signal from the SRS control unit | Key ON: changes state after the ~6 s bulb check |
| **Dash lights** | B1 · RED/BLK | +12 V when the parking lights or headlights are on (fuse 42, small light) | Lights on: ~12 V to ground |
| **Ground** | A16 · BLK, B4 · BLK, C5 · BLK | Cluster grounds | Use a chassis ground ring terminal instead |

Power for the original gauges is A7 · YEL and B5 · YEL (hot in ON). You don't need those.

**About the SRS signal:** on this car the SRS light is driven by a small circuit *inside* the cluster, which listens to the SRS unit on C3. The optocoupler circuit (section 3) feeds C3 a light pull-up from C1 through 10 kΩ and lights when the SRS unit pulls C3 low. At key-on the light on your screen should come on for about 6 seconds and then go out. If it does the opposite (off at first, then stays on), set `SRS_INVERT = true` in the Arduino sketch and re-upload.

### SRS safety

- **Never** unplug, probe, or splice anything with a **yellow connector or yellow wiring.** That's the airbag system.
- Only tap C1 and C3 **at the cluster plug**.
- Disconnect the battery and wait at least 3 minutes before working near the cluster.
- If your screen's SRS light ever shows on after the bulb check, have the airbag system checked. Don't ignore it.

---

## 3. Signal conditioning

![Wiring diagram](docs/wiring.png)

Never connect car wiring directly to the Arduino. The car's "12 V" is 14.4 V when running. It spikes during cranking and load dumps. The tach line can spike much higher. Every signal goes through an optocoupler, so the car and the Arduino share no electrical connection.

All seven circuits use the same output side:

```
                PC817
   Arduino pin ──── pin 4 (collector)
   Arduino GND ──── pin 3 (emitter)
   (pin uses INPUT_PULLUP: reads LOW when the car signal is active)
```

### Left turn, right turn, dash lights (+12 V when ON)

```
  car wire ──[2.2kΩ]──┬── PC817 pin 1 (anode)
                      │
                   1N4148 (cathode toward the anode side)
                      │
  chassis GND ────────┴── PC817 pin 2 (cathode)
```

That's about 6 mA at 14.4 V. The 1N4148 across the LED, reversed, protects it from negative spikes.

### High beam (across the indicator: B8 + / B7 −)

This Prelude switches the headlight **ground** side, so the factory indicator sits between B8 and B7. The optocoupler goes in the same place, so it lights exactly when the factory indicator would (including flash-to-pass):

```
  B8 RED/YEL ──[2.2kΩ]──┬── PC817 pin 1
                        1N4148 (reverse, across LED)
  B7 RED/BLU ───────────┴── PC817 pin 2
```

### SRS (C1 + / C3 −)

```
  C1 YEL ──[10kΩ]──┬── PC817 pin 1
                   1N4148 (reverse, across LED)
  C3 BLU ──────────┴── PC817 pin 2
```

The 10 kΩ keeps the current on the SRS line to about 1 mA.

### VSS (speed)

```
  A4 ORG ──[1kΩ]──┬── PC817 pin 1
                  1N4148 (reverse, across LED)
  chassis GND ────┴── PC817 pin 2
```

The ECU keeps its own pull-up on this wire, so the signal is still there with the cluster unplugged. The optocoupler adds almost no load, so the ECU's and cruise control's speed readings aren't affected.

### Tach

```
  B3 BLU ──[10kΩ ½W]──┬───────────┬── PC817 pin 1
                      15V zener   1N4148 (reverse)
                      (to GND)    │
  chassis GND ────────┴───────────┴── PC817 pin 2
```

The zener clamps the ignition spikes. If the reading is jumpy or doubled, add a 0.01 µF capacitor across the optocoupler's output (pin 4 to pin 3). Then raise `TACH_MIN_PERIOD_US` in the sketch.

### Arduino pins

| Arduino pin | Signal |
|---|---|
| D2 (INT0) | Tach |
| D3 (INT1) | VSS |
| D4 | Left turn |
| D5 | Right turn |
| D6 | High beam |
| D7 | SRS |
| D8 | Dash lights (night dimming) |
| USB | To Pi (power + data) |

The port-to-port map with all 24 wires numbered is in `docs/connections.png`.

---

## 4. Power

- Feed the buck converter from an **ignition-switched** fused circuit: ACC or IGN1 through a fuse tap.
- Connect buck 5 V output → Pi USB-C power input. The Pi powers the Arduino over USB.
- Connect a second 5 V lead from the buck → the screen's USB power port. Waveshare warns the screen can draw more than a Pi USB port supplies at high brightness, so don't power it from the Pi. (The USB port also carries touch, which the dash doesn't use.)
- Put the buck converter ground on clean chassis ground. Use the same ground point as the optocoupler inputs.

Because the Pi is read-only (section 6), cutting power with the key is safe. No shutdown button is needed.

---

## 5. Arduino setup

1. Open `prelude_cluster.ino` in the Arduino IDE. Select your board and upload it.
2. Open the Serial Monitor at **115200 baud**, set to **Newline**. You should see `$D,...` lines.
3. **Set your current mileage.** Use tenths of a mile, so 187,345.2 mi → `1873452`:
   ```
   SETODO 1873452
   ```
4. **Calibrate the speedometer.** `VSS_PULSES_PER_MILE` depends on your transmission and tires.
   - Find a measured mile, or use highway mile markers or GPS.
   - Before the mile, send `CALRESET`. After the mile, send `CAL`. The number it prints is your pulses per mile.
   - Put that number in `VSS_PULSES_PER_MILE` and re-upload. Do a longer run for more accuracy: divide the count by the miles driven.
5. **Check the tach.** Compare the reading to the factory tach, or to a timing light with an rpm readout. If it reads double or half, change `TACH_PULSES_PER_REV`.

How the odometer saves:

- The Arduino saves the odometer to EEPROM every 0.1 mile.
- It rotates across 128 slots to spread out wear, which gives roughly 1.2 million miles of EEPROM life.
- Each record has a checksum, so a power cut mid-write can't corrupt your mileage.

> **Odometer law (US):** if you replace a vehicle's odometer reading, federal law requires it to be set to the true mileage (that's what `SETODO` is for). If it can't be, you must put a disclosure notice on the driver's door frame. Write down your factory odometer reading before you start.

---

## 6. Raspberry Pi setup

1. Flash **Raspberry Pi OS Lite (64-bit)** with Raspberry Pi Imager. In the Imager settings, set the username to `pi` and enable SSH.
2. Copy the project over and install the dependencies:
   ```bash
   scp -r prelude_dash pi@<pi-ip>:/home/pi/
   ssh pi@<pi-ip>
   sudo apt update
   sudo apt install -y python3-pygame python3-serial fonts-dejavu-core
   sudo usermod -aG dialout,video,input,render pi
   ```
3. **Screen.** Raspberry Pi OS Bookworm usually detects the Waveshare 11.9" on its own. The panel is portrait (320 wide × 1480 tall); `dash.py` draws the dash sideways and rotates it itself (`ROTATE = 90` at the top of `dash.py`), so no rotation setting is needed for the dash. If the dash shows up upside down, run it with `--rotate 270` (or change `ROTATE`).

   If the screen stays black, add Waveshare's settings to `/boot/firmware/config.txt` and reboot:
   ```
   max_framebuffer_height=1480
   hdmi_group=2
   hdmi_mode=87
   hdmi_timings=320 0 80 16 32 1480 0 16 4 12 0 0 0 60 0 42000000 3
   ```
   Optional: to make the boot text sideways too, add `video=HDMI-A-1:320x1480M@60,rotate=90` to the start of the single line in `/boot/firmware/cmdline.txt`. (Waveshare's page shows `400x1280` there, which looks copied from their 7.9" screen; use `320x1480` for this one.)

4. Test it. Use demo mode first, then plug in the Arduino:
   ```bash
   cd ~/prelude_dash/pi
   SDL_VIDEODRIVER=kmsdrm python3 dash.py --demo
   SDL_VIDEODRIVER=kmsdrm python3 dash.py
   ```
5. Start it at boot:
   ```bash
   sudo cp prelude-dash.service /etc/systemd/system/
   sudo systemctl enable --now prelude-dash
   ```
6. **Make the Pi read-only.** Do this last, after everything works:
   ```bash
   sudo raspi-config
   ```
   Go to **Performance Options → Overlay File System → Enable**, and say **Yes** to making the boot partition read-only too. Reboot.

   Any changes made from now on vanish at reboot. To update the code later, disable the overlay in `raspi-config`, reboot, make your changes, then enable it again.

**Faster boot (optional):** `sudo systemctl disable bluetooth hciuart` and add `boot_delay=0` and `disable_splash=1` to `/boot/firmware/config.txt`. Expect about 8–15 s from key-on to gauges, depending on the Pi model.

---

## 7. Serial protocol

The Arduino sends one line every 25 ms (40 per second):

```
$D,<rpm>,<mph×10>,<odometer tenths>,<flags>
$D,5850,724,1873452,5
```

| Flag bit | Meaning |
|---|---|
| 0 (1) | Left turn |
| 1 (2) | Right turn |
| 2 (4) | High beam |
| 3 (8) | SRS warning |
| 4 (16) | Dash lights on (screen dims) |

Lines starting with `#` are status messages and the Pi ignores them. If the Pi gets no data for 1 second, the screen shows **NO SIGNAL FROM ARDUINO**.

## 8. Customizing the look

There are three screen styles:

- **vfd** (default): modeled on an 80s factory digital cluster. Aqua-green glowing segments, a red redline zone drawn as outlined boxes until you reach it, a blue high-beam icon, thin teal frame lines with angled corners, a striped side panel, and the odometer in its own window. The turn signals sit side by side with the high beam between them above the odometer, and the SRS light is below it. It has an ultra-wide layout made for the Waveshare 11.9" (1480×320) and a taller one for screens like 1280×400 or 800×480.
- **neon**: same layout, synthwave look: neon cyan and magenta, a perspective grid behind the tach, CRT scanlines and the Orbitron sci-fi typeface. Run `dash.py --theme neon`.
- **modern**: round gauges. Run `dash.py --theme modern`.

Colors for the vfd and neon styles are in the `STYLES` table at the top of `pi/theme_retro.py`, along with switches for each effect (glow tint, grid, scanlines, angled corners, odometer window).

**Night dimming:** when the parking lights or headlights are on, the dash dims to `NIGHT_BRIGHTNESS` (top of `pi/dash.py`, default 35%). The Waveshare 11.9" has no software backlight control (only the ON/OFF button on its back, long-press to change brightness), so the dash darkens the picture itself. Set the screen's own brightness with that button for daytime, then tune `NIGHT_BRIGHTNESS` for night. On screens that do expose a backlight (e.g. the official Pi DSI screen), the dash uses the real backlight instead.

For a different screen, add `--size WxH` (as seen in the car) and `--rotate 0/90/270` to the `ExecStart` line in `prelude-dash.service`. **Frame rate:** the dash runs at up to 60 fps (`FPS` at the top of `pi/dash.py`); the Arduino sends fresh readings 40 times a second and the dash smooths between them. Run `dash.py --showfps` to see the real frame rate in the corner. If it can't hold 60 on your Pi, set `GLOW = False` at the top of `pi/theme_retro.py` (the glow is most of the drawing work), or set `FPS = 30`.


The top of `dash.py` has the screen size and rotation, redline (7000 rpm for the H23A1; 7200 for an H22 swap, for example), maximum speed on the gauge, and colors. To preview changes on any computer without a Pi or Arduino:

```bash
pip install pygame pyserial
python3 dash.py --demo --windowed
```
# Custom-Prelude-Dash
# Custom-Prelude-Dash
