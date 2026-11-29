# 0003. WiFi UDP broadcast from the boards, not Bluetooth or USB

- **Status:** Accepted (security: version 2 of the packet format, planned)
- **Date:** 2026-11-29

## Context
The arm should work without a cable to the computer, and several boards (and later several arms) should run at
once. The boards on hand are ESP8266s, which have WiFi but no Bluetooth.

## Decision
Each board broadcasts one small binary packet per 10 ms on UDP port 47600, tagged with its chip id and a sequence
number. The laptop listens; nothing needs to know any board's IP. WiFi details are set over USB and kept on the
board.

## Consequences
- Any number of boards; the receiver tells them apart by chip id.
- Lost packets are counted from sequence gaps. On a weak signal (−75 dBm or worse) a lot are lost.
- Anyone on the network can read or fake packets. Version 2 adds a per-board HMAC tag and replay protection
  ([protocol.md](../architecture/protocol.md)).
- Networks that block broadcast, or need eduroam-style logins, don't work.
