// AS5600 bench test on a NodeMCU (ESP8266): analog OUT on A0, plus the chip's own report over I2C if wired.
//
// Wiring (AS5600 module -> NodeMCU):
//   VCC -> 3V3   GND -> G   OUT -> A0   DIR -> GND
//   optional, for diagnosis: SDA -> D2 (GPIO4)   SCL -> D1 (GPIO5)      GPO not connected
// NodeMCU's A0 has a divider on the board, so 0..3.3 V reads as 0..1023.
//
// Serial at 115200, 10 lines a second:
//   angle=<deg> (<median>/1023) spread <lo>..<hi> | i2c=<deg> magnet: <OK/TOO WEAK/TOO STRONG/NONE> agc=<n> mag=<n>
// i2c / magnet / agc / mag appear only when SDA and SCL are connected.
//   magnet OK and i2c sweeping 0..360 while A0 doesn't -> the analog output or A0 wiring is the problem.
//   magnet NONE or TOO WEAK while twisting a correct magnet at ~1 mm -> the chip isn't sensing (damaged chip).
//   agc: chip gain, 0..128 on 3.3 V; high = weak field (move closer), near 0 = strong field (move away).

#include <Wire.h>

const int N = 64;
const uint8_t AS5600 = 0x36;
bool haveI2C = false;

int cmp(const void *a, const void *b) { return *(const int *)a - *(const int *)b; }

int read8(uint8_t reg) {
  Wire.beginTransmission(AS5600);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom(AS5600, (uint8_t)1) != 1) return -1;
  return Wire.read();
}

int read12(uint8_t reg) {
  Wire.beginTransmission(AS5600);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom(AS5600, (uint8_t)2) != 2) return -1;
  int hi = Wire.read(), lo = Wire.read();
  return ((hi & 0x0F) << 8) | lo;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Wire.begin(4, 5);  // SDA = D2, SCL = D1
  Wire.beginTransmission(AS5600);
  haveI2C = Wire.endTransmission() == 0;
  Serial.println("\nAS5600 test (ESP8266)");
  Serial.println(haveI2C ? "found AS5600 on I2C" : "no I2C (fine if SDA/SCL aren't wired): analog only");
}

void dumpConfig() {  // output settings: what OUT is told to do
  int zmco = read8(0x00), zpos = read12(0x01), mpos = read12(0x03), mang = read12(0x05);
  int ch = read8(0x07), cl = read8(0x08);
  int outs = (cl >> 4) & 3, pwmf = (cl >> 6) & 3, pm = cl & 3, hyst = (cl >> 2) & 3, wd = (ch >> 5) & 1;
  const char *o = outs == 0 ? "ANALOG full range" : outs == 1 ? "ANALOG 10-90%" : "PWM";
  Serial.printf("CONFIG zmco=%d zpos=%d mpos=%d mang=%d conf=0x%02X%02X -> OUT=%s pwmf=%d pm=%d hyst=%d wd=%d\n",
                zmco, zpos, mpos, mang, ch, cl, o, pwmf, pm, hyst, wd);
}

void loop() {
  int s[N];
  for (int i = 0; i < N; i++) { s[i] = analogRead(A0); delayMicroseconds(150); }
  qsort(s, N, sizeof(int), cmp);
  int med = s[N / 2];
  Serial.printf("angle=%6.1f (%4d/1023) spread %4d..%4d", min(med, 1023) * 360.0 / 1023.0, med, s[0], s[N - 1]);

  if (!haveI2C) {  // retry now and then, so jumpers can be added while it runs
    static int tries = 0;
    if (++tries % 10 == 0) { Wire.beginTransmission(AS5600); haveI2C = Wire.endTransmission() == 0; }
  }
  static int n = 0;
  if (haveI2C && n++ % 20 == 0) dumpConfig();
  if (haveI2C) {
    int raw = read12(0x0C), status = read8(0x0B), agc = read8(0x1A), mag = read12(0x1B);
    const char *m = "NONE";
    if (status < 0) m = "I2C ERROR";
    else if (status & 0x08) m = "TOO STRONG";
    else if (status & 0x10) m = "TOO WEAK";
    else if (status & 0x20) m = "OK";
    Serial.printf(" | i2c=%6.1f magnet: %-10s agc=%3d mag=%4d status=0x%02X",
                  raw < 0 ? -1.0 : raw * 360.0 / 4096.0, m, agc, mag, status);
  }
  Serial.println();
  delay(90);
}
