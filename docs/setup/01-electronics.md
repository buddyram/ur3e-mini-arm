# 01. Wire the encoders

Each joint has one AS5600 board. Each NodeMCU (ESP8266) reads up to 3 of them, so two NodeMCUs cover all
6 joints. No soldering is needed beyond the AS5600's pin headers: plain female-to-female jumper wires work.

## Find the pins

The AS5600 board has two rows:
- **3-pin row:** VCC (square pad), OUT, GND.
- **4-pin row:** DIR (square pad), SCL, SDA, GPO.

If the board is already built into a module and you can't see the labels, use
[`hardware/electronics/as5600-pinout.html`](../../hardware/electronics/as5600-pinout.html). It shows both sides
and how to find VCC and GND with a multimeter. **Don't guess VCC and GND.**

## Wire it

Every encoder needs four connections to the NodeMCU, plus SDA and SCL on its own pair of pins:

| AS5600 | NodeMCU |
| --- | --- |
| VCC | 3V3 (not VIN: that's 5 V) |
| GND | G |
| DIR | G (it must not float) |
| OUT, GPO | not connected |

| Channel | SDA | SCL |
| --- | --- | --- |
| 0 | D2 | D1 |
| 1 | D5 | D6 |
| 2 | D7 | D3 |

The NodeMCU has three 3V3 pins and four G pins, enough for two encoders without splitting a wire. For the
third, use a small breadboard or a Y-splice for 3V3 and G. **Don't use D8, RX or TX.** D3 must be high when the
board starts; I2C keeps it high, so channel 2 is fine.

Why each encoder needs its own pins: every AS5600 has the same I2C address (0x36), so they can't share one bus
([ADR 0002](../adr/0002-one-i2c-pin-pair-per-encoder.md)).

## Magnet

Use the 5 × 2 mm magnet that comes with the board. It must be **diametrically** magnetised (poles on the curved
side), centred over the chip, about 1 mm away. The module design holds it there. To check a loose magnet, see
[`hardware/electronics/as5600-magnet-placement.html`](../../hardware/electronics/as5600-magnet-placement.html).

## Test one encoder first

Flash `apps/as5600-bench-esp8266` (wiring at the top of the file) or use the encoder node with the
serial-viewer app ([03](03-receiver-and-apps.md)). Turn the magnet a full circle: the angle should sweep
0–360° smoothly, and the magnet status should read OK.
