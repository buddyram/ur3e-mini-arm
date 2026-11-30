"""List the encoder boards on the network: python3 -m mini_arm.boards [seconds]  ->  "<board> <ip>" per line.

Broadcasts "LAHI?" to the hello port; each board answers "LAIS <board>" to us. Works while a receiver is running
(boards that send straight to it never reach a second listener). Older firmware that doesn't answer is still found
by listening for its broadcast packets.
"""

from __future__ import annotations

import socket
import sys
import time

from . import protocol


def find(seconds: float = 2.0) -> dict[str, str]:
    found: dict[str, str] = {}
    ask = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ask.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    ask.bind(("", 0))
    ask.settimeout(0.1)
    listen = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if hasattr(socket, "SO_REUSEPORT"):
        listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    try:
        listen.bind(("", protocol.PORT))  # hears old firmware's broadcasts; optional
    except OSError:
        listen.close()
        listen = None
    else:
        listen.settimeout(0.1)
    end, next_ask = time.time() + seconds, 0.0
    while time.time() < end:
        if time.time() > next_ask:
            try:
                ask.sendto(protocol.HELLO + b"?", ("255.255.255.255", protocol.HELLO_PORT))
            except OSError:
                pass
            next_ask = time.time() + 0.5
        try:
            data, (ip, _) = ask.recvfrom(64)
            if data.startswith(b"LAIS "):
                found[data[5:].decode(errors="replace").strip()] = ip
        except (socket.timeout, OSError):
            pass
        if listen is None:
            continue
        try:
            data, (ip, _) = listen.recvfrom(512)
            p = protocol.parse(data)
            if p:
                found.setdefault(p.board, ip)
        except (socket.timeout, OSError):
            pass
    return found


if __name__ == "__main__":
    for board, ip in sorted(find(float(sys.argv[1]) if len(sys.argv) > 1 else 2.0).items()):
        print(board, ip)
