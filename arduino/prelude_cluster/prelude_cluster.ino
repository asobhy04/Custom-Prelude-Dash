/*
 * prelude_cluster.ino
 * 1992 Honda Prelude Si – gauge signal reader / odometer keeper
 *
 * Board:   Arduino Nano / Uno (ATmega328P, 5 V)
 * Output:  USB serial @ 115200 to the Raspberry Pi, 40 lines per second:
 *
 *          $D,<rpm>,<mph x10>,<odometer tenths>,<flags>
 *
 *          flags bit 0 = left turn, bit 1 = right turn,
 *                bit 2 = high beam, bit 3 = SRS warning,
 *                bit 4 = dash lights on (parking/headlights) -> Pi dims screen
 *
 * Commands (send from the Arduino IDE serial monitor, newline terminated):
 *          SETODO <tenths>   set the odometer, e.g. SETODO 1873452 = 187345.2 mi
 *          CAL               print raw VSS pulse count (for calibration)
 *          CALRESET          zero the raw VSS pulse counter
 *
 * All car signals go through the conditioning circuits in README.md.
 * Every input is active LOW at the Arduino pin (optocoupler / transistor
 * pulls the pin to ground when the car signal is present).
 */

#include <EEPROM.h>

// ---------------- Pins ----------------
const uint8_t PIN_TACH  = 2;   // INT0 – tach signal (via optocoupler)
const uint8_t PIN_VSS   = 3;   // INT1 – vehicle speed sensor (via optocoupler)
const uint8_t PIN_LEFT  = 4;   // left turn indicator  (via optocoupler)
const uint8_t PIN_RIGHT = 5;   // right turn indicator (via optocoupler)
const uint8_t PIN_HIGH  = 6;   // high beam indicator  (via optocoupler)
const uint8_t PIN_SRS   = 7;   // SRS warning lamp     (via optocoupler)
const uint8_t PIN_LIGHTS = 8;  // dash lights on, cluster B1 RED/BLK (via optocoupler)

// The SRS signal (cluster C3, BLU) comes from the SRS unit. If the SRS light on the
// screen is ON when it should be OFF (it should come on for ~6 s at key-on, then go
// out), flip this to true and re-upload.
const bool SRS_INVERT = false;

// ---------------- Calibration ----------------
// 4-cylinder, wasted-spark-free distributor ignition: 2 tach pulses per crank rev.
const uint32_t TACH_PULSES_PER_REV = 2;

// VSS pulses per mile. THIS MUST BE CALIBRATED for your transmission and
// tire size – see "Calibrating the speedometer" in README.md.
const uint32_t VSS_PULSES_PER_MILE = 4000;

// Noise rejection: ignore pulses closer together than this.
// Tach: 9,000 rpm x 2 pulses = 300 Hz = 3.3 ms between pulses.
// VSS:  160 mph at 4000 ppm   = 178 Hz = 5.6 ms between pulses.
const uint32_t TACH_MIN_PERIOD_US = 1500;
const uint32_t VSS_MIN_PERIOD_US  = 2500;

// No pulses for this long => reading is zero.
const uint32_t TACH_TIMEOUT_US = 400000UL;   // below ~75 rpm
const uint32_t VSS_TIMEOUT_US  = 1500000UL;  // below ~0.6 mph

const uint32_t REPORT_INTERVAL_MS = 25;      // 40 Hz to the Pi

// ---------------- Interrupt state ----------------
volatile uint32_t tachLastUs = 0, tachSumUs = 0;
volatile uint16_t tachCount = 0;

volatile uint32_t vssLastUs = 0, vssSumUs = 0;
volatile uint16_t vssCount = 0;
volatile uint32_t vssRawTotal = 0;      // for calibration
volatile uint32_t odoAccum = 0;         // +10 per pulse; one tenth-mile per VSS_PULSES_PER_MILE
volatile uint16_t pendingTenths = 0;

void isrTach() {
  uint32_t now = micros();
  uint32_t dt = now - tachLastUs;
  if (dt < TACH_MIN_PERIOD_US) return;          // coil ringing / noise
  tachLastUs = now;
  if (dt < TACH_TIMEOUT_US) { tachSumUs += dt; tachCount++; }
}

void isrVss() {
  uint32_t now = micros();
  uint32_t dt = now - vssLastUs;
  if (dt < VSS_MIN_PERIOD_US) return;
  vssLastUs = now;
  if (dt < VSS_TIMEOUT_US) { vssSumUs += dt; vssCount++; }
  vssRawTotal++;
  odoAccum += 10;
  if (odoAccum >= VSS_PULSES_PER_MILE) {        // exact integer math, no drift
    odoAccum -= VSS_PULSES_PER_MILE;
    pendingTenths++;
  }
}

// ---------------- Odometer storage (wear-levelled EEPROM) ----------------
// 128 slots x 8 bytes. Each record = value + bitwise-inverted value, so a
// write interrupted by power loss is detected and ignored.
// 128 slots x 100,000 writes x 0.1 mi  ≈  1.28 million miles of life.
const uint8_t  ODO_SLOTS = 128;
uint32_t odoTenths = 0;
uint8_t  odoSlot = 0;

bool readSlot(uint8_t slot, uint32_t &val) {
  uint32_t v, inv;
  EEPROM.get(slot * 8, v);
  EEPROM.get(slot * 8 + 4, inv);
  if (v != ~inv) return false;
  val = v;
  return true;
}

void writeSlot(uint8_t slot, uint32_t val) {
  EEPROM.put(slot * 8, val);
  EEPROM.put(slot * 8 + 4, (uint32_t)~val);
}

void loadOdometer() {
  bool found = false;
  for (uint8_t i = 0; i < ODO_SLOTS; i++) {
    uint32_t v;
    if (readSlot(i, v) && (!found || v > odoTenths)) {
      odoTenths = v; odoSlot = i; found = true;
    }
  }
  if (!found) { odoTenths = 0; odoSlot = 0; writeSlot(0, 0); }
}

void saveOdometer() {
  odoSlot = (odoSlot + 1) % ODO_SLOTS;
  writeSlot(odoSlot, odoTenths);
}

void setOdometer(uint32_t tenths) {
  for (uint16_t a = 0; a < ODO_SLOTS * 8; a++) EEPROM.update(a, 0xFF);  // invalidate all
  odoTenths = tenths; odoSlot = 0;
  writeSlot(0, odoTenths);
}

// ---------------- Readings ----------------
uint16_t rpm = 0;
uint16_t mph10 = 0;

void updateReadings() {
  uint32_t tSum, vSum, tLast, vLast; uint16_t tCnt, vCnt, newTenths;
  noInterrupts();
  tSum = tachSumUs; tCnt = tachCount; tLast = tachLastUs;
  vSum = vssSumUs;  vCnt = vssCount;  vLast = vssLastUs;
  newTenths = pendingTenths;
  tachSumUs = 0; tachCount = 0;
  vssSumUs = 0;  vssCount = 0;
  pendingTenths = 0;
  interrupts();

  uint32_t now = micros();

  // RPM = pulses/sec * 60 / pulses-per-rev, averaged over this window
  if (tCnt > 0)                             rpm = (uint32_t)((60.0e6 * tCnt) / ((float)tSum * TACH_PULSES_PER_REV));
  else if (now - tLast > TACH_TIMEOUT_US)   rpm = 0;   // otherwise hold last value

  // MPH = pulses/sec * 3600 / pulses-per-mile
  if (vCnt > 0)                             mph10 = (uint32_t)((36.0e9 * vCnt) / ((float)vSum * VSS_PULSES_PER_MILE));
  else if (now - vLast > VSS_TIMEOUT_US)    mph10 = 0;

  if (newTenths > 0) {
    odoTenths += newTenths;
    saveOdometer();                          // at most one EEPROM write per 0.1 mi
  }
}

uint8_t readFlags() {
  uint8_t f = 0;
  if (digitalRead(PIN_LEFT)  == LOW) f |= 0x01;
  if (digitalRead(PIN_RIGHT) == LOW) f |= 0x02;
  if (digitalRead(PIN_HIGH)  == LOW) f |= 0x04;
  if ((digitalRead(PIN_SRS) == LOW) != SRS_INVERT) f |= 0x08;
  if (digitalRead(PIN_LIGHTS) == LOW) f |= 0x10;
  return f;
}

// ---------------- Serial commands ----------------
char cmdBuf[32];
uint8_t cmdLen = 0;

void handleCommand(char *cmd) {
  if (strncmp(cmd, "SETODO ", 7) == 0) {
    uint32_t v = strtoul(cmd + 7, NULL, 10);
    setOdometer(v);
    Serial.print(F("#ODO SET ")); Serial.println(odoTenths);
  } else if (strcmp(cmd, "CAL") == 0) {
    noInterrupts(); uint32_t n = vssRawTotal; interrupts();
    Serial.print(F("#VSS PULSES ")); Serial.println(n);
  } else if (strcmp(cmd, "CALRESET") == 0) {
    noInterrupts(); vssRawTotal = 0; interrupts();
    Serial.println(F("#VSS PULSES RESET"));
  }
}

void pollSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (cmdLen) { cmdBuf[cmdLen] = 0; handleCommand(cmdBuf); cmdLen = 0; }
    } else if (cmdLen < sizeof(cmdBuf) - 1) {
      cmdBuf[cmdLen++] = c;
    }
  }
}

// ---------------- Main ----------------
void setup() {
  Serial.begin(115200);
  pinMode(PIN_TACH, INPUT_PULLUP);
  pinMode(PIN_VSS, INPUT_PULLUP);
  pinMode(PIN_LEFT, INPUT_PULLUP);
  pinMode(PIN_RIGHT, INPUT_PULLUP);
  pinMode(PIN_HIGH, INPUT_PULLUP);
  pinMode(PIN_SRS, INPUT_PULLUP);
  pinMode(PIN_LIGHTS, INPUT_PULLUP);

  loadOdometer();

  attachInterrupt(digitalPinToInterrupt(PIN_TACH), isrTach, FALLING);
  attachInterrupt(digitalPinToInterrupt(PIN_VSS), isrVss, FALLING);
  Serial.println(F("#PRELUDE CLUSTER READY"));
}

void loop() {
  static uint32_t lastReport = 0;
  pollSerial();
  if (millis() - lastReport >= REPORT_INTERVAL_MS) {
    lastReport += REPORT_INTERVAL_MS;
    updateReadings();
    Serial.print(F("$D,"));
    Serial.print(rpm);       Serial.print(',');
    Serial.print(mph10);     Serial.print(',');
    Serial.print(odoTenths); Serial.print(',');
    Serial.println(readFlags());
  }
}
