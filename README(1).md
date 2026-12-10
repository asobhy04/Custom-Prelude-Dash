# Prelude Si Digital Dash

A digital dash for a 1992 Honda Prelude Si. An Arduino reads the cluster signals and keeps the odometer. A read-only Raspberry Pi draws the gauges on an LCD.

```
 Car harness ──► signal conditioning ──► Arduino Nano ──USB──► Raspberry Pi ──HDMI──► 11.9" LCD
 (tach, VSS,      (2N3904 transistor      counts pulses,        draws gauges,
  turn L/R,        stages, protect the     keeps odometer        stores nothing
  high beam, SRS)  5V Arduino from 12V)    in EEPROM             (read-only SD)
```

The screen shows the speedometer, tachometer, odometer, left and right turn signals, high beam, and SRS light.

## Files

| File | What it is |
|---|---|
| `arduino/prelude_cluster/prelude_cluster.ino` | Arduino firmware |
| `pi/dash.py` | Display program for the Pi (Python + pygame) |
| `pi/prelude-dash.service` | Starts the dash automatically at boot |
| `install.sh` | One-command Pi installer (section 6) |
| `pcb/` | Order-ready JLCPCB version of the input board: Gerbers, BOM, CPL, schematic, KiCad files and `HOW_TO_ORDER.txt` (section 3) |
| `preview_vfd.png` | Default screen (80s digital-cluster style), as it looks on the Waveshare 11.9" |
| `preview_vfd_redline.png` | Same screen near redline with the right signal and SRS light on |
| `preview_vfd_night.png` | Same screen dimmed with the lights on |
| `preview_amber.png`, `preview_amber_redline.png`, `preview_amber_night.png` | Amber style (`--theme amber`) |
| `preview_neon.png` | Synthwave style (`--theme neon`) |
| `preview_classic.png` | Default style on a taller screen (1280×400) |
| `preview_modern.png` | Optional round-gauge screen (`--theme modern`) |
| `pi/theme_retro.py` | Drawing code for the vfd, amber and neon screens |
| `pi/fonts/` | Orbitron typeface for the neon style (SIL Open Font License, see `OFL.txt`) |
| `docs/wiring.png` / `docs/wiring.svg` | Full wiring diagram (regenerate with `docs/make_wiring.py`) |
| `docs/connections.png` / `docs/connections.svg` | Port-to-port connection map with numbered wire list (regenerate with `docs/make_connections.py`) |
| `docs/perfboard.png` / `docs/perfboard.svg` | Hole-by-hole perfboard layout for the 7-channel input board, with a parts table and soldering order (regenerate with `docs/make_perfboard.py`, which also checks every connection against the schematic) |
| `docs/perfboard_detail.png` / `docs/perfboard_detail.svg` | Large component-side view of the same layout with every part named and every polarity marked (made by the same script) |
| `docs/perfboard_back.png` / `docs/perfboard_back.svg` | The solder side exactly as you see it after turning the board over (column A on the right), with every bridge and wire run |

---

## 1. Parts

- Arduino Nano (or Uno). 5 V, ATmega328P.
- Raspberry Pi 3B+, 4, or 5.
- Screen: **Waveshare 11.9" HDMI LCD** (320×1480, used sideways as 1480×320). The code is set up for it by default. Other screens work with `--size` and `--rotate`.
- Micro-HDMI to HDMI cable (Pi 4/5), and a USB-C lead to power the screen.

Input board, 7 channels (Digi-Key part numbers; order a few spares of each):

| Qty | Part | Digi-Key / Mfr part |
|---|---|---|
| 1 | 47 kΩ ½ W, 350 V (tach first resistor) | Stackpole CF12JT47K0 |
| 20 | 47 kΩ ¼ W | Stackpole CF14JT47K0 |
| 7 | 10 kΩ ¼ W (pull-ups) | Stackpole CF14JT10K0 |
| 7 | 1 kΩ ¼ W (series to Nano) | Stackpole CF14JT1K00 |
| 7 | 1 nF C0G ceramic | KYOCERA AVX SR201A102JARTR1 |
| 1 | 100 nF X7R ceramic (C3) | KEMET C320C104K3R5TA |
| 1 | 10 µF tantalum, 16 V (C4) | KEMET T350E106K016AT |
| 7 | 1N4148 diode | onsemi 1N4148TR |
| 7 | 18 V TVS, 600 W, unidirectional | Littelfuse P6KE22A |
| 7 | 2N3904 NPN | Diotec 2N3904 |

An optional 8th channel for the dash lights (B1 → D9) takes one more of each channel part (3 × 47 kΩ, 10 kΩ, 1 kΩ, 1 nF, 1N4148, TVS, 2N3904). The perfboard layout doesn't include it; without it the screen dims with the headlights only.

- 12 V→5 V converter rated **5 A**, automotive-grade, with a USB-C plug for the Pi. A second one (or the Pi's USB port, section 4) powers the screen.
- Fuse tap and an inline 5 A fuse for the dash power feed (the Pi 5 and screen together can draw about 2.5 A from the 12 V side).
- 7 × 9 cm pad-per-hole perfboard (30 × 24 holes), 3 × 4-pin pluggable 5.08 mm terminals, 9 single male header pins, a small project box, Posi-Taps or solder and adhesive heat-shrink.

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
| **Headlights on** | B8 · RED/YEL | Headlight feed (+ side of the high-beam indicator) | Headlights on: ~12 V to ground |
| **High beam** | B7 · RED/BLU | High-beam ground return, switched by the dimmer switch | Headlights on: ~12 V on low beam, ~0 V on high beam |
| **SRS signal** | C3 · BLU | Signal from the SRS control unit (SRS unit pin 11) | Key ON: changes state after the ~6 s bulb check |
| **Dash lights** | B1 · RED/BLK | +12 V when the parking lights or headlights are on (fuse 42, small light) | Lights on: ~12 V to ground |
| **Ground** | A16 · BLK, B4 · BLK, C5 · BLK | Cluster grounds | Use a chassis ground ring terminal instead |

Power for the original gauges is A7 · YEL and B5 · YEL (hot in ON). You don't need those.

**About the SRS signal:** on this car the SRS light is driven by a small circuit *inside* the cluster, which listens to the SRS unit on C3. The input board taps C3 at high impedance (about 0.1 mA to ground) and only watches the line. Before relying on it, measure C3 to ground during the ~6 s bulb check and after it. At key-on the light on your screen should come on for about 6 seconds and then go out. If it does the opposite, flip `SRS_INVERT` in the Arduino sketch and re-upload.

### SRS safety

- **Never** unplug, probe, or splice anything with a **yellow connector or yellow wiring.** That's the airbag system.
- Only tap C1 and C3 **at the cluster plug**.
- Disconnect the battery and wait at least 3 minutes before working near the cluster.
- If your screen's SRS light ever shows on after the bulb check, have the airbag system checked. Don't ignore it.

---

## 3. Signal conditioning

![Wiring diagram](docs/wiring.png)

Never connect car wiring directly to the Arduino. The car's "12 V" is 14.4 V when running. It spikes during cranking and load dumps. The tach line can spike to a few hundred volts. Every signal goes through its own transistor stage, so the Arduino only ever sees 0 V or 5 V.

All channels use the same stage:

```
                                               +5V (Nano)
                                                  │
                                               [10kΩ]  pull-up
                                                  │
                                                  ├──[1kΩ]──► Arduino pin
                                                  │
                                                  C
  car wire ─┬─[47kΩ]─[47kΩ]─┬──────┬──────┬───── B   2N3904
            │               │      │      │       E
           TVS           [47kΩ]   1nF  1N4148     │
        (P6KE22A)           │      │   (cathode   │
            │               │      │    to base)  │
            └───────────────┴──────┴──────┴───────┴── chassis GND + Arduino GND
```

- Wire at ~12 V → transistor on → pin reads **LOW**. Wire at 0 V → the 10 kΩ pulls the pin **HIGH**.
- Each input draws about 0.1 mA, so the factory gauges, the ECU and cruise control don't notice the tap.
- The TVS clamps spikes, the 1N4148 blocks negative spikes at the base, and the 1 nF filters noise.
- Unlike the old optocoupler board, the car and the Arduino share one ground. Tie the board's ground to chassis ground at J1 and to the Nano's GND.
- C3 (100 nF) and C4 (10 µF tantalum, + to 5 V) go across +5V and GND where the 5 V enters the board.

### Tach (different from the others)

The tach wire carries ignition-coil kickback, so on this channel the TVS sits **after** the first resistor, and that resistor is the ½ W, 350 V part:

```
  B3 BLU ──[47kΩ ½W 350V]──┬──[47kΩ]── (rest of the stage as above)
                          TVS
                           │
  chassis GND ─────────────┘
```

A TVS directly on the tach wire would load the ignition coil. The sketch also filters out coil ringing in software (see section 5, "Check the tach").

### High beam

This Prelude switches the high beams on their **ground** side. B7 sits at ~12 V on low beam and ~0 V on high beam, but it's also ~0 V with the headlights off. So the board reads both B8 (headlights on) and B7, and the sketch reports high beam only when B8 is on and B7 is at 0 V.

### Arduino pins

| Arduino pin | Signal |
|---|---|
| D2 (INT0) | Tach (B3) |
| D3 (INT1) | VSS (A4) |
| D4 | Left turn (B9) |
| D5 | Right turn (B10) |
| D6 | Headlights on (B8) |
| D7 | High beam (B7) |
| D8 | SRS (C3) |
| D9 | Dash lights (B1), optional 8th channel; leave empty if not built |
| +5V | Pull-up rail and C3/C4 |
| GND | Board ground → chassis ground |
| USB | To Pi (power + data) |

The port-to-port map with all 25 wires numbered is in `docs/connections.png` (wires 8 and 17 are the optional dash-light channel).

### Building the board

![Perfboard layout](docs/perfboard.png)

`docs/perfboard.png` shows where every part goes (and `docs/perfboard_detail.png` is a large, labeled view of the top side) on a 7 × 9 cm pad-per-hole perfboard (30 × 24 holes, not stripboard), which holes to bridge on the back, and the order to solder things in. Holes are named like a chessboard (column letter + row number, e.g. E4).

- The 7 channels sit in four column groups. The three J1 terminal blocks have their pins in row 1, with a few unused positions so the pins line up with the channels. The order is TACH, VSS, –, LEFT | RIGHT, –, HEAD, HIBEAM | –, SRS, GND, –.
- On the back, the ground bus along row 1 must be **insulated** wire, stripped and soldered only at C1, I1, O1, U1 and AB1, because it passes the terminal pins in that row. A bare wire there would short every input to ground. Row 22 is the +5 V bus (bare wire is fine there).
- Small parts stand upright. Diodes and TVS stand on the signal-side hole with the band at the bottom.
- On TACH the TVS goes after the ½ W resistor (B7), not on the input.
- The 2N3904s in row 14 (TACH, LEFT, HEAD, SRS) face up; the ones in row 20 (VSS, RIGHT, HIBEAM) face down.
- Before connecting the car, test one channel on the bench with 12 V: touch 12 V to its J1 input and the matching Nano pin should read LOW.

### Printed circuit board (optional v2)

`pcb/` holds a factory-made replacement for the perfboard: 46 × 46.5 mm, 2 layers, with the 60 small parts soldered by JLCPCB. Follow `pcb/HOW_TO_ORDER.txt`.

- **The plug** is an 8-pin 5.08 mm pluggable terminal along the top edge. Left to right: GND, SRS, HIBEAM, HEAD, RIGHT, LEFT, VSS, TACH.
- **The Nano plugs straight onto the board** with its USB end to the LEFT (marked "< USB"). The pins are the same as above, so the sketch doesn't change. Never plug it in turned around.
- **Circuit changes from the perfboard:**
  - Every channel has its 18 V zener **after** the first 47k, like the tach above. The 1N4148 is gone, because the zener also clamps negative spikes.
  - The tach's first resistor is three 15k 0805 resistors in series, rated 450 V in total.
- **You solder 3 parts:** the 8-pin header (LCSC C31423, plug C71376) and two 1×15 female headers for the Nano.
- **Before paying,** check JLCPCB's placement preview: each transistor's single pin should face the plug, and each zener's band should be on the end nearest the plug.

---

## 4. Power

- Feed the 12 V → 5 V converter from an **ignition-switched** fused circuit: ACC or IGN1 through a fuse tap and a 5 A inline fuse.
- Plug the converter's USB-C lead into the Pi. The Pi powers the Arduino over USB.
- Power the screen one of two ways:
  - **A second converter** (they're often sold in 2-packs), fed from the same fused 12 V. This is the sturdiest option.
  - **The Pi's USB port.** Add `usb_max_current_enable=1` to `/boot/firmware/config.txt`; without it the Pi 5 limits its USB ports to 600 mA when the supply isn't USB-C PD. Run `vcgencmd get_throttled` with the dash running: `throttled=0x0` means no undervoltage.
- Put the converter ground on clean chassis ground. Use the same ground point as the input board.
- Start the car before the Pi boots if you can. Some converters let the Pi hang on a slow or dipping 12 V supply; the Pi 5's power button recovers it.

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
   - This car (205/45R17 tires) is currently set to **4104**. The factory figure is 4104; the tire math says about 4039.
   - Every time you upload a new copy of the sketch, carry your number over to line 57. A fresh file may still say 4000.
5. **Check the tach.** Compare the reading to the factory tach, or to a timing light with an rpm readout. If it reads double or half, change `TACH_PULSES_PER_REV`.
   - **Spikes:** the ignition coil rings after each spark, and some of that ringing can look like an extra spark, which makes the needle jump up. The sketch ignores pulses closer than 3 ms apart (`TACH_MIN_PERIOD_US`), and any pulse sooner than 60% of the last spark gap (`TACH_REJECT_PCT`). It compares against the shorter of the last two gaps, so a fast rev or a missed spark can't make it start dropping real sparks.
   - The rpm itself is computed the same lively way as always: no averaging on the Arduino. If a spike still gets through, raise `TACH_REJECT_PCT` to 70.

How the odometer saves:

- The Arduino saves the odometer to EEPROM every 0.1 mile.
- It rotates across 128 slots to spread out wear, which gives roughly 1.2 million miles of EEPROM life.
- Each record has a checksum, so a power cut mid-write can't corrupt your mileage.

> **Odometer law (US):** if you replace a vehicle's odometer reading, federal law requires it to be set to the true mileage (that's what `SETODO` is for). If it can't be, you must put a disclosure notice on the driver's door frame. Write down your factory odometer reading before you start.

---

## 6. Raspberry Pi setup

### Install

1. Flash **Raspberry Pi OS (64-bit)** with Raspberry Pi Imager. Lite or the desktop version both work.
   - In Imager's settings, set a username and password and **your Wi-Fi**: the installer needs internet. Turn on SSH too if you'd like to work from your PC.
2. Get the files onto the Pi. Either:
   - **From your PC:** take the SD card out and put it back in, then drag the `prelude_dash` folder (with `install.sh` and `pi/` inside) onto the **bootfs** drive. Or:
   - **On the Pi (desktop version):** download the zip in the browser, then right-click it and choose **Extract Here**.
3. On the Pi, run the installer, with the path to wherever the folder is:
   ```bash
   sudo bash /boot/firmware/prelude_dash/install.sh      # copied onto bootfs
   sudo bash ~/Downloads/prelude_dash/install.sh         # downloaded on the Pi
   ```
   It installs pygame, pyserial and the fonts, and gives the user access to the USB port and screen. It sets `usb_max_current_enable=1`, installs the service, switches the Pi to **boot to the console** (no desktop), and reboots into the dash.
   - Typing `install.sh` without `sudo bash` in front gives "command not found".
   - If you run it from a root shell (after `sudo su`), the files land in `/root/prelude_dash` and the dash runs as root. That works fine; just use `/root/prelude_dash/pi/dash.py` as the path wherever this README says `~/prelude_dash`.

### How it starts

- The `prelude-dash` service starts the dash at every boot, with no login.
- If it fails to get the screen (for example, the screen is slow to wake), it **retries every 3 seconds forever**: `Restart=on-failure`, `StartLimitIntervalSec=0`.
- **The desktop must be off.** The dash draws straight to the screen (`kmsdrm`), and a running desktop holds the screen. The error is `pygame.error: kmsdrm not available`. The installer turns the desktop off; to do it by hand, run `sudo systemctl set-default multi-user.target`. To get the desktop back, run `sudo systemctl set-default graphical.target`.

### Getting to the terminal

- Plug in a keyboard; a 2.4 GHz wireless one with a USB dongle works with no setup. Press **Esc**: the dash closes and **stays closed** until the next reboot, leaving you at the terminal. A crash still restarts it.
- **Ctrl+Alt+F2 does nothing** while the dash owns the screen.
- **SSH from your PC** also works while the dash is running: `ssh <user>@<pi-ip>`.
- After a change, start the dash again with `sudo systemctl start prelude-dash` or `sudo reboot`.
- If the dash doesn't appear, run these and look at the error:
  ```bash
  systemctl status prelude-dash --no-pager
  journalctl -u prelude-dash -b --no-pager | tail -30
  ```

### Screen

Raspberry Pi OS Bookworm usually detects the Waveshare 11.9" on its own. The panel is portrait (320 wide × 1480 tall). `dash.py` draws the dash sideways and rotates it itself (`ROTATE = 90` at the top of `dash.py`). If it shows upside down, add `--rotate 270` to the `ExecStart` line in `/etc/systemd/system/prelude-dash.service`. Then run `sudo systemctl daemon-reload && sudo systemctl restart prelude-dash`.

If the screen stays black, add Waveshare's settings to `/boot/firmware/config.txt` and reboot:
```
max_framebuffer_height=1480
hdmi_group=2
hdmi_mode=87
hdmi_timings=320 0 80 16 32 1480 0 16 4 12 0 0 0 60 0 42000000 3
```

### Faster boot

The dash's service starts as soon as the system is up; it doesn't wait for everything else to finish. These turn off services a car doesn't need:
```bash
sudo systemctl disable NetworkManager-wait-online.service bluetooth.service ModemManager.service cups.service cups.socket cups.path apt-daily.timer apt-daily-upgrade.timer
sudo touch /etc/cloud/cloud-init.disabled
```
Wi-Fi still works; the Pi just stops waiting for it at boot. Check the result with `systemd-analyze`. For a Bluetooth keyboard, turn Bluetooth back on: `sudo systemctl enable --now bluetooth`. Pair before going read-only.

### Read-only mode (do this last)

When everything works in the car:
```bash
sudo raspi-config
```
Go to **Performance Options → Overlay File System → Yes**, and **Yes** to write-protecting the boot partition. Then reboot.

- **Check it:** `sudo raspi-config nonint get_overlay_now` prints **0** when read-only is ON and **1** when it's off.
- **Changes vanish at reboot while it's on.** That includes editing `dash.py`, such as `NIGHT_BRIGHTNESS`. To change anything:
  1. Turn the overlay **off** (same menu, **No**), and reboot.
  2. Make the change.
  3. Turn it back **on**, and reboot.
- The odometer, `SETODO` and calibration live on the Arduino, so they work either way.
- Test it by turning the key off while the dash is running: it should come straight back every time.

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

There are four screen styles:

- **vfd** (default): modeled on an 80s factory digital cluster. Aqua-green glowing segments, a red redline zone drawn as outlined boxes until you reach it, a blue high-beam icon, thin teal frame lines with angled corners, a striped side panel, and the odometer in its own window. The turn signals sit side by side with the high beam between them above the odometer, and the SRS light is below it. It has an ultra-wide layout made for the Waveshare 11.9" (1480×320) and a taller one for screens like 1280×400 or 800×480.
- **amber**: the vfd design lit in BMW E36-style 605 nm orange, with green turn arrows, a blue high beam and a deeper red for redline and SRS so they stand apart from the orange. Run `dash.py --theme amber`, or add `--theme amber` to the `ExecStart` line in `prelude-dash.service`.
- **neon**: same layout, synthwave look: neon cyan and magenta, a perspective grid behind the tach, CRT scanlines and the Orbitron sci-fi typeface. Run `dash.py --theme neon`.
- **modern**: round gauges. Run `dash.py --theme modern`.

Colors for the vfd and neon styles are in the `STYLES` table at the top of `pi/theme_retro.py`, along with switches for each effect (glow tint, grid, scanlines, angled corners, odometer window).

**Night dimming:** when the parking lights or headlights are on, the dash dims to `NIGHT_BRIGHTNESS` (top of `pi/dash.py`, default 0.35). That's the pixel level, and screens aren't linear: 0.35 looks like about 10% of daytime brightness, 0.5 about 22%, 0.6 about 32% and 0.75 about 53%. Raise the number for a brighter night screen. It fades over about 1 second (`DIM_FADE`). To change it on the Pi (with read-only mode **off**), run:
```bash
sudo sed -i 's/^NIGHT_BRIGHTNESS = .*/NIGHT_BRIGHTNESS = 0.5/' ~/prelude_dash/pi/dash.py
```

The Waveshare 11.9" has no software backlight control (only the ON/OFF button on its back, long-press to change brightness), so the dash darkens the picture itself. Set the screen's own brightness with that button for daytime, then tune `NIGHT_BRIGHTNESS` for night. On screens that do expose a backlight (e.g. the official Pi DSI screen), the dash uses the real backlight instead.

For a different screen, add `--size WxH` (as seen in the car) and `--rotate 0/90/270` to the `ExecStart` line in `prelude-dash.service`. **Frame rate:** the dash runs at up to 60 fps (`FPS` at the top of `pi/dash.py`); the Arduino sends fresh readings 40 times a second and the dash smooths between them. Run `dash.py --showfps` to see the real frame rate in the corner. If it can't hold 60 on your Pi, set `GLOW = False` at the top of `pi/theme_retro.py` (the glow is most of the drawing work), or set `FPS = 30`.


The top of `dash.py` has the screen size and rotation, redline (`REDLINE`, set to 6200 rpm; it drives every theme), maximum speed on the gauge, and colors. To preview changes on any computer without a Pi or Arduino:

```bash
pip install pygame pyserial
python3 dash.py --demo --windowed
```
