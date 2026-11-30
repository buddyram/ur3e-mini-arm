// Leader arm encoder node: one NodeMCU (ESP8266) reads up to 6 AS5600s and sends their angles over WiFi.
//
// Every board runs this same program. Which board and channel is which joint is set on the laptop
// (the receiver's state/joints.json, set from its pages), so boards can be swapped without reflashing.
//
// Wiring: every AS5600 gets VCC -> 3V3, GND -> G, DIR -> GND (the NodeMCU has three 3V3 and four G pins).
// Each AS5600 gets its own pair of I2C pins (they all have address 0x36, so they can't share a bus),
// so every wire goes pin to pin, nothing to split or solder:
//   channel 0: SDA D2, SCL D1     channel 1: SDA D5, SCL D6     channel 2: SDA D7, SCL D3
// D3 must be high when the board starts; I2C keeps it high, so that's fine. Don't use D8, RX or TX.
// Follow button (optional, either board): a push button between D4 and G, either way round. Pressed = the follower
// moves, like holding HOLD TO FOLLOW. The board's blue LED lights while it's pressed. Don't hold it while powering on.
//
// WiFi is set over USB, and the board remembers it after power-off. Easiest: the wifi-setup app
// (open http://127.0.0.1:8766/setup while `mise run receiver` runs). Or type these at 115200 baud:
//   ssid <network name>     spaces allowed
//   pass <password>         saves both and connects; "pass" alone for a network with no password
//   status                  saved network, connection, IP, and why it isn't connecting
//   scan                    list the networks the board can hear (2.4 GHz only)
//   forget                  erase the saved network
// The ESP8266 only joins 2.4 GHz networks with a plain password (WPA2-Personal), not eduroam-style logins.
// The password is kept in the board's flash unencrypted, like any ESP8266 WiFi setting.
//
// Sends 100 packets a second: straight to each receiver that sent a "LAHI" hello to port 47601 in the last 3 s,
// back to the address and port the hello came from; or by broadcast to UDP port 47600 while none has. Format in docs/architecture/protocol.md.
// Serial prints the IP, the channels it found and their angles once a second, and 20 times a second
//   enc ch0=<raw 0..4095>,<status hex> ch1=-- ...     (-- = no sensor on that channel)
// for the serial-viewer app. USB works with no WiFi at all.
//
// Updates over WiFi (ArduinoOTA, port 8266) once this has been flashed by USB: `mise run fw:ota`. The password is
// ota_pass.h, written by the fw tasks from apps/receiver/state/ota_pass (gitignored). Without it, OTA is off.

#include <ESP8266WiFi.h>
#include <WiFiUdp.h>
#include <Wire.h>
#if __has_include("ota_pass.h")
#include <ArduinoOTA.h>
#include "ota_pass.h"  // #define OTA_PASS "..."
#endif

#ifndef TARGET_IP
#define TARGET_IP ""  // empty = broadcast to the local network; or the laptop's IP, e.g. "192.168.1.20"
#endif

const uint16_t PORT = 47600;
const uint16_t HELLO_PORT = 47601;  // receivers send "LAHI" here, about once a second, to get packets sent to them
const uint32_t SUB_TIMEOUT_MS = 3000;
const int MAX_SUBS = 4;
const uint8_t SDA_PINS[] = {4, 14, 13};  // D2 D5 D7
const uint8_t SCL_PINS[] = {5, 12, 0};   // D1 D6 D3
const int NCH = sizeof(SDA_PINS);
const uint8_t AS5600 = 0x36;
const uint32_t PERIOD_US = 10000;                   // 100 Hz
const uint8_t BUTTON_PIN = 2;      // D4, to G through the button; internal pull-up
const uint8_t BUTTON_CH = 0xB0;    // sent as an extra entry: status bit7 = present, bit0 = pressed

struct __attribute__((packed)) Header {
  char magic[2];   // 'L' 'A'
  uint8_t ver;     // 1
  uint8_t type;    // 1 = angles
  uint32_t board;  // ESP chip id
  uint32_t seq;
  uint32_t t_ms;
  int8_t rssi;     // WiFi signal, dBm
  uint8_t n;       // channel entries that follow
};
struct __attribute__((packed)) Entry {
  uint8_t ch;
  uint8_t status;  // bit7 = sensor answered; bit5 magnet detected, bit4 too weak, bit3 too strong
  uint16_t raw;    // 0..4095, one turn
};

WiFiUDP udp;
WiFiUDP hello;
IPAddress dest;
struct Sub { IPAddress ip; uint16_t port; uint32_t seen; bool used; };  // sent to ip:port, where the hello came from
Sub subs[MAX_SUBS];

// A receiver asked for packets: remember it. Sending to each receiver directly (not broadcast) gets WiFi's
// acknowledgements and retries, and faster rates: far fewer lost packets.
void readHellos() {
  int n;
  while ((n = hello.parsePacket()) > 0) {
    char b[8];
    int len = hello.read(b, sizeof(b));
    if (len < 4 || memcmp(b, "LAHI", 4) != 0) continue;
    IPAddress from = hello.remoteIP();
    uint16_t fromPort = hello.remotePort();  // each program gets its own stream, even several on one computer
    if (len >= 5 && b[4] == '?') {  // "LAHI?": a board finder asking who's here; answer it, don't subscribe it
      char reply[16];
      int rl = snprintf(reply, sizeof reply, "LAIS %06x", ESP.getChipId());
      hello.beginPacket(from, hello.remotePort());
      hello.write(reply, rl);
      hello.endPacket();
      continue;
    }
    int slot = -1, oldest = 0;
    for (int i = 0; i < MAX_SUBS; i++) {
      if (subs[i].used && subs[i].ip == from && subs[i].port == fromPort) { slot = i; break; }
      if (!subs[i].used && slot < 0) slot = i;
      if (subs[i].seen < subs[oldest].seen) oldest = i;
    }
    if (slot < 0) slot = oldest;
    subs[slot] = {from, fromPort, millis(), true};
  }
}

int activeSubs() {
  int n = 0;
  for (int i = 0; i < MAX_SUBS; i++)
    if (subs[i].used && millis() - subs[i].seen < SUB_TIMEOUT_MS) n++;
  return n;
}
uint32_t seq = 0;
Entry last[NCH];

bool readChannel(int c, Entry &e) {  // on failure e.status stays 0
  Wire.begin(SDA_PINS[c], SCL_PINS[c]);
  Wire.setClock(400000);
  e.ch = c;
  e.status = 0;
  e.raw = 0;
  Wire.beginTransmission(AS5600);
  Wire.write(0x0B);  // STATUS, then RAW ANGLE high and low
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(AS5600, (uint8_t)3) != 3) return false;
  uint8_t st = Wire.read(), hi = Wire.read(), lo = Wire.read();
  e.status = 0x80 | (st & 0x38);
  e.raw = ((hi & 0x0F) << 8) | lo;
  return true;
}

void updateDest() {
  if (strlen(TARGET_IP) > 0) {
    dest.fromString(TARGET_IP);
  } else {
    uint32_t ip = WiFi.localIP(), mask = WiFi.subnetMask();
    dest = IPAddress(ip | ~mask);
  }
}

String newSsid;

// Switch the radio fully off and on. Plain WiFi.mode(WIFI_STA) can leave it asleep after
// WiFi.disconnect(true) (scan finds nothing, saving a network does nothing), even across a restart.
void radioOn() {
  WiFi.mode(WIFI_OFF);
  delay(50);
  WiFi.mode(WIFI_STA);
  delay(50);
}

const char *reason(int st) {
  switch (st) {
    case WL_NO_SSID_AVAIL: return "network not found: it may be 5 GHz only, hidden, or too far (try scan)";
    case WL_WRONG_PASSWORD: return "wrong password";
    case WL_CONNECT_FAILED: return "the router turned it away: usually a wrong password; also WPA3-only or eduroam-style networks";
    case WL_CONNECTION_LOST: return "connection lost";
    default: return "still trying";
  }
}

void printStatus() {
  String saved = WiFi.SSID();  // the saved network, even while not connected
  if (saved.length() == 0) Serial.println("WIFI none saved: send  ssid <name>  then  pass <password>");
  else if (WiFi.status() == WL_CONNECTED)
    Serial.printf("WIFI connected to \"%s\" ip %s rssi %d\n", saved.c_str(), WiFi.localIP().toString().c_str(), WiFi.RSSI());
  else Serial.printf("WIFI trying \"%s\": %s (saved password: %u characters)\n", saved.c_str(), reason(WiFi.status()), WiFi.psk().length());
}

void scan() {  // only 2.4 GHz networks show up: the ESP8266 can't hear 5 GHz
  Serial.println("SCAN start");
  int n = WiFi.scanNetworks();
  for (int i = 0; i < n; i++) {
    uint8_t e = WiFi.encryptionType(i);
    const char *enc = e == ENC_TYPE_NONE ? "open" : e == ENC_TYPE_WEP ? "WEP" : e == ENC_TYPE_TKIP ? "WPA" : "WPA2";
    Serial.printf("NET %d %d %s %s\n", WiFi.RSSI(i), WiFi.channel(i), enc, WiFi.SSID(i).c_str());
  }
  Serial.printf("SCAN done %d\n", n);
  WiFi.scanDelete();
}

void handleLine(String line) {  // USB commands, see the top of the file
  line.trim();
  if (line.startsWith("ssid ")) {
    newSsid = line.substring(5);
    newSsid.trim();
    Serial.printf("OK ssid \"%s\"; now send  pass <password>\n", newSsid.c_str());
  } else if (line == "pass" || line.startsWith("pass ")) {
    if (newSsid.length() == 0) { Serial.println("ERR send  ssid <name>  first"); return; }
    String pw = line.length() > 5 ? line.substring(5) : "";  // spaces inside the password are kept
    if (pw.length() > 0 && pw.length() < 8) { Serial.println("ERR a WPA2 password is at least 8 characters"); return; }
    Serial.printf("OK saved \"%s\" with a %u-character password; connecting\n", newSsid.c_str(), pw.length());
    WiFi.begin(newSsid.c_str(), pw.c_str());  // persistent: stored in flash
    newSsid = "";
  } else if (line == "forget") {
    WiFi.disconnect(true);  // also erases the saved network, and switches the radio off
    radioOn();
    Serial.println("OK forgot the saved network");
  } else if (line == "status") {
    printStatus();
  } else if (line == "scan") {
    scan();
  } else if (line.length()) {
    Serial.println("ERR commands: ssid <name> | pass <password> | status | scan | forget");
  }
}

void readSerial() {
  static String buf;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (buf.length()) handleLine(buf); buf = ""; }
    else if (buf.length() < 100) buf += c;
  }
}

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.printf("\nleader encoder node, board %06x\n", ESP.getChipId());
  WiFi.persistent(true);
  radioOn();
  WiFi.setSleepMode(WIFI_NONE_SLEEP);  // modem sleep adds up to 100 ms of delay
  WiFi.setAutoReconnect(true);
  if (WiFi.SSID().length()) WiFi.begin();  // the saved network
  printStatus();
  udp.begin(PORT);
  hello.begin(HELLO_PORT);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
}

bool buttonPressed() {  // 20 ms debounce
  static bool state = false, lastRaw = false;
  static uint32_t since = 0;
  bool raw = digitalRead(BUTTON_PIN) == LOW;
  if (raw != lastRaw) { lastRaw = raw; since = millis(); }
  if (millis() - since >= 20) state = raw;
  return state;
}

void loop() {
  static uint32_t next = micros(), lastPrint = 0;
  static bool wasUp = false;

  readSerial();
  static int lastSt = -1;
  int st = WiFi.status();
  if (st != lastSt && st != WL_CONNECTED && WiFi.SSID().length()) printStatus();  // say why, as soon as it changes
  lastSt = st;
  bool up = st == WL_CONNECTED;
  if (up && !wasUp) {
    updateDest();
    Serial.printf("WIFI up: %s, sending to %s:%u\n", WiFi.localIP().toString().c_str(), dest.toString().c_str(), PORT);
#ifdef OTA_PASS
    static bool otaStarted = false;
    if (!otaStarted) {
      char name[24];
      snprintf(name, sizeof name, "mini-arm-%06x", ESP.getChipId());
      ArduinoOTA.setHostname(name);
      ArduinoOTA.setPassword(OTA_PASS);
      ArduinoOTA.onStart([] { Serial.println("OTA: updating, joints paused"); });
      ArduinoOTA.onEnd([] { Serial.println("OTA: done, restarting"); });
      ArduinoOTA.onError([](ota_error_t e) { Serial.printf("OTA: failed (%u)\n", e); });
      ArduinoOTA.begin();
      otaStarted = true;
      Serial.printf("OTA ready: %s\n", name);
    }
#endif
  }
#ifdef OTA_PASS
  if (up) ArduinoOTA.handle();
#endif
  if (!up && wasUp) Serial.println("WIFI lost, reconnecting");
  wasUp = up;

  uint8_t buf[sizeof(Header) + (NCH + 1) * sizeof(Entry)];
  Header *h = (Header *)buf;
  Entry *e = (Entry *)(buf + sizeof(Header));
  int n = 0;
  for (int c = 0; c < NCH; c++) {
    readChannel(c, last[c]);
    if (last[c].status & 0x80) e[n++] = last[c];  // only channels that answered are sent
  }
  e[n++] = {BUTTON_CH, (uint8_t)(0x80 | (buttonPressed() ? 1 : 0)), 0};

  if (up) {
    h->magic[0] = 'L'; h->magic[1] = 'A';
    h->ver = 1; h->type = 1;
    h->board = ESP.getChipId();
    h->seq = seq++;
    h->t_ms = millis();
    h->rssi = WiFi.RSSI();
    h->n = n;
    readHellos();
    size_t len = sizeof(Header) + n * sizeof(Entry);
    if (activeSubs() == 0) {  // nobody asked yet: broadcast, so receivers can find this board
      udp.beginPacket(dest, PORT);
      udp.write(buf, len);
      udp.endPacket();
    } else {
      for (int i = 0; i < MAX_SUBS; i++) {
        if (!subs[i].used || millis() - subs[i].seen >= SUB_TIMEOUT_MS) continue;
        udp.beginPacket(subs[i].ip, subs[i].port);
        udp.write(buf, len);
        udp.endPacket();
      }
    }
  }

  static uint32_t lastEnc = 0;
  if (millis() - lastEnc >= 50) {  // 20 a second for the serial-viewer app; works with or without WiFi
    lastEnc = millis();
    Serial.print("enc");
    for (int c = 0; c < NCH; c++) {
      if (last[c].status & 0x80) Serial.printf(" ch%d=%d,%02x", c, last[c].raw, last[c].status);
      else Serial.printf(" ch%d=--", c);
    }
    Serial.println();
  }

  if (millis() - lastPrint >= 1000) {
    lastPrint = millis();
    Serial.printf("%s rssi=%d subs=%d |", up ? WiFi.localIP().toString().c_str() : "no-wifi", up ? WiFi.RSSI() : 0, activeSubs());
    for (int c = 0; c < NCH; c++) {
      if (last[c].status & 0x80) Serial.printf(" ch%d=%5.1f%s", c, last[c].raw * 360.0 / 4096.0, (last[c].status & 0x20) ? "" : "(no magnet)");
      else Serial.printf(" ch%d=--", c);
    }
    Serial.println();
  }

  next += PERIOD_US;
  int32_t wait = (int32_t)(next - micros());
  if (wait > 0) delayMicroseconds(wait);
  else next = micros();  // fell behind (WiFi stall): don't try to catch up
  yield();
}
