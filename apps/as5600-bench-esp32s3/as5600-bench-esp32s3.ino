// AS5600 bench test for the leader arm: one board on an ESP32-S3 DevKit.
//
// Wiring (AS5600 module -> ESP32-S3):
//   VCC -> 3V3        GND -> GND
//   SDA -> GPIO 8     SCL -> GPIO 9      (I2C, address 0x36)
//   OUT -> GPIO 4     (analog angle, ADC1)
//   DIR -> GND        (angle increases clockwise looking at the chip; do NOT leave DIR floating)
//   GPO -> not connected
//
// Arduino IDE: board "ESP32S3 Dev Module", USB CDC On Boot: Enabled, Serial Monitor at 115200.
// Prints 10x per second:
//   i2c=<deg> analog=<deg> | magnet: OK / TOO WEAK (too far) / TOO STRONG (too close) / NONE | agc=<0-255> mag=<n>
// Turn the magnet slowly: both angles should sweep 0..360 smoothly and agree within a degree or two.
// agc is the chip's gain: ~128 is ideal; near 255 = magnet too far, near 0 = too close (on 3.3 V, max is 128).

#include <Wire.h>

const int PIN_SDA = 8, PIN_SCL = 9, PIN_OUT = 4;
const uint8_t AS5600 = 0x36;

int read8(uint8_t reg) {
  Wire.beginTransmission(AS5600);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom(AS5600, (uint8_t)1) != 1) return -1;
  return Wire.read();
}

int read12(uint8_t reg) {  // high byte at reg, low byte at reg + 1
  Wire.beginTransmission(AS5600);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom(AS5600, (uint8_t)2) != 2) return -1;
  int hi = Wire.read(), lo = Wire.read();
  return ((hi & 0x0F) << 8) | lo;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_OUT, ADC_11db);  // 0..~3.1 V range
  Serial.println("AS5600 test");
  Wire.beginTransmission(AS5600);
  Serial.println(Wire.endTransmission() == 0 ? "found AS5600 at 0x36"
                                             : "no I2C (fine if SDA/SCL aren't wired): showing analog OUT only");
}

void loop() {
  int raw = read12(0x0C);       // RAW ANGLE, 0..4095
  int status = read8(0x0B);     // bit5 MD magnet detected, bit4 ML too weak, bit3 MH too strong
  int agc = read8(0x1A);
  int mag = read12(0x1B);       // MAGNITUDE
  long a = 0;
  for (int i = 0; i < 16; i++) a += analogReadMilliVolts(PIN_OUT);
  float mv = a / 16.0;

  const char *m = "NONE (no magnet)";
  if (status >= 0) {
    if (status & 0x08) m = "TOO STRONG (too close)";
    else if (status & 0x10) m = "TOO WEAK (too far)";
    else if (status & 0x20) m = "OK";
  }
  // Lowest/highest OUT voltage seen: after one full slow turn they should be ~0 and ~3300 mV.
  static float lo = 1e9, hi = -1e9;
  if (mv < lo) lo = mv;
  if (mv > hi) hi = mv;
  if (raw < 0) {  // analog-only wiring (no SDA/SCL): just the angle from OUT
    Serial.printf("analog=%6.1f deg (%4.0f mV)   seen %4.0f..%4.0f mV\n", mv / 3300.0 * 360.0, mv, lo, hi);
  } else {
    Serial.printf("i2c=%6.1f  analog=%6.1f (%4.0f mV) | magnet: %-22s agc=%3d mag=%4d\n",
                  raw * 360.0 / 4096.0, mv / 3300.0 * 360.0, mv, m, agc, mag);
  }
  delay(100);
}
