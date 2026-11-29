# 0002. Read the encoders over I2C, one pin pair per encoder

- **Status:** Accepted
- **Date:** 2026-11-29

## Context
Every AS5600 has the fixed I2C address 0x36, so several can't share a bus. The board also has an analog OUT,
but an ESP8266 has only one analog input, and on the first board OUT stayed stuck while I2C read correctly.
Options: an I2C multiplexer (TCA9548A, not on hand), the AS5600L (programmable address), a shared SCL with one
SDA per encoder, or a full SDA/SCL pair per encoder.

## Decision
Each encoder gets its own SDA/SCL pair, and the firmware points the I2C peripheral at each pair in turn.
Channel 0 is D2/D1, 1 is D5/D6, 2 is D7/D3: three per NodeMCU.

## Consequences
- Plain jumper wires, pin to pin, with nothing to split or solder.
- I2C also gives the magnet status (too close, too far, none), which the apps show.
- Three per board, so two boards for six joints. A shared SCL would allow more per board, but needs a split wire.
