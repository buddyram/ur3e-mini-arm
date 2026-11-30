"""The encoder boards' UDP packets (version 1): decode them, and build fake ones for testing.

Format: docs/architecture/protocol.md. Standard library only.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

PORT = 47600
HELLO_PORT = 47601    # send HELLO here, about once a second, and a board sends its packets straight to you
HELLO = b"LAHI"
HELLO_EVERY_S = 1.0
BUTTON_CH = 0xB0      # entry for the follow button, not an encoder: status bit0 = pressed
HEADER = struct.Struct("<2sBBIIIbB")  # magic, ver, type, board, seq, t_ms, rssi, n
ENTRY = struct.Struct("<BBH")         # ch, status, raw

ANSWERED = 0x80        # the sensor replied over I2C
MAGNET_OK = 0x20       # AS5600 "magnet detected"
MAGNET_WEAK = 0x10     # too far
MAGNET_STRONG = 0x08   # too close
COUNTS = 4096          # raw counts per turn


@dataclass
class Packet:
    board: str              # chip id as 6 hex digits, e.g. "b2c9bb"
    seq: int
    t_ms: int
    rssi: int               # dBm
    channels: dict          # ch -> (raw 0..4095, status)
    button: bool | None = None  # follow button on D4 (None: firmware without it)


def parse(data: bytes) -> Packet | None:
    """Decode one packet; None if it isn't a valid version-1 angles packet."""
    if len(data) < HEADER.size:
        return None
    magic, ver, typ, board, seq, t_ms, rssi, n = HEADER.unpack_from(data)
    if magic != b"LA" or ver != 1 or typ != 1 or len(data) < HEADER.size + n * ENTRY.size:
        return None
    ch, button = {}, None
    for i in range(n):
        c, status, raw = ENTRY.unpack_from(data, HEADER.size + i * ENTRY.size)
        if c == BUTTON_CH:
            button = bool(status & 1)
        else:
            ch[c] = (raw, status)
    return Packet(f"{board:06x}", seq, t_ms, rssi, ch, button)


def build(board: int, seq: int, t_ms: int, rssi: int, channels: dict) -> bytes:
    """Encode a packet (what the firmware sends); channels: ch -> (raw, status)."""
    body = b"".join(ENTRY.pack(c, s, r % COUNTS) for c, (r, s) in sorted(channels.items()))
    return HEADER.pack(b"LA", 1, 1, board, seq, t_ms & 0xFFFFFFFF, rssi, len(channels)) + body


def magnet(status: int) -> str:
    """A short word for a channel's status byte."""
    if not status & ANSWERED:
        return "no sensor"
    if status & MAGNET_STRONG:
        return "too close"
    if status & MAGNET_WEAK:
        return "too far"
    return "ok" if status & MAGNET_OK else "no magnet"


if __name__ == "__main__":  # self-check: python3 -m mini_arm.protocol
    p = parse(build(0xB2C9BB, 7, 1234, -70, {0: (2048, 0xA0), 1: (4095, 0x90)}))
    assert p and p.board == "b2c9bb" and p.seq == 7 and p.channels == {0: (2048, 0xA0), 1: (4095, 0x90)}
    assert magnet(0xA0) == "ok" and magnet(0x90) == "too far" and magnet(0) == "no sensor"
    assert parse(b"junk") is None
    print("protocol ok")
