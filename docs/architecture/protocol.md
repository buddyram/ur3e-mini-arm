# Leader arm encoder packets (version 1)

Each encoder board sends one UDP packet every 10 ms to port **47600**. All numbers are little-endian.

**Who gets them:** a receiver sends the 4 bytes `LAHI` to a board's port **47601** about once a second. The board
then sends its packets straight to every receiver that did so in the last 3 s (up to 4), to the IP **and port** the
hello came from, so two programs on one computer each get every packet. With none, it
broadcasts to its local network, which is how receivers find a board in the first place. Sending to each receiver
directly matters: WiFi acknowledges and retries those, and sends them faster; broadcasts get neither, and drop.

**Finding boards:** `LAHI?` (5 bytes) to port 47601, broadcast is fine, gets the answer `LAIS <board hex>` sent back
to the asking port, without subscribing. `python3 -m mini_arm.boards` does this; `mise run fw:ota` uses it.

## Header, 18 bytes

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 0 | 2 | magic | `LA` |
| 2 | 1 | ver | `1` |
| 3 | 1 | type | `1` = angles |
| 4 | 4 | board | the ESP8266 chip id; shown as 6 hex digits, e.g. `a1b2c3` |
| 8 | 4 | seq | counts up by 1 per packet; a gap means lost packets, going back means the board restarted |
| 12 | 4 | t_ms | board clock, ms since start |
| 16 | 1 | rssi | WiFi signal, dBm, signed |
| 17 | 1 | n | how many channel entries follow |

## Channel entry, 4 bytes, repeated n times

| Offset | Size | Field | Meaning |
|---|---|---|---|
| 0 | 1 | ch | channel 0–2 (SDA/SCL pins: 0 = D2/D1, 1 = D5/D6, 2 = D7/D3) |
| 1 | 1 | status | bit 7 = sensor answered; bit 5 = magnet detected; bit 4 = too weak; bit 3 = too strong |
| 2 | 2 | raw | angle, 0–4095 for one turn |

Only channels whose sensor answered are listed.

## Joints

Boards don't know their joints. `apps/receiver/state/joints.json` on the laptop maps
`"<board>:<ch>"` to a joint name, so any board can be swapped or rewired without reflashing.

## Later: signed packets (version 2)

Version 1 has no protection: anyone on the network can read or fake packets. The plan for version 2:

- Each board gets its own secret key, set over USB like the WiFi and listed on the laptop.
- `ver` becomes `2` and the packet ends with the first 16 bytes of HMAC-SHA256(key, everything before it).
  The ESP8266 core includes this (BearSSL), so no extra library is needed.
- The laptop drops packets with a bad tag, and packets whose `seq` isn't newer than the last one
  (a recorded packet can't be replayed). A board that restarts sends a new random 32-bit `boot` value,
  so its `seq` starting over is accepted.
- This proves who sent a packet, but doesn't hide the angles. Hiding them isn't needed for joint angles.
