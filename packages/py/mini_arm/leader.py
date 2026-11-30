"""The mini arm as a leader: listen for the encoder boards and give UR3e joint angles (radians).

    from mini_arm.leader import Leader
    leader = Leader()                    # starts a background UDP listener
    q, live = leader.ur3e_angles()       # 6 angles in UR3e joint convention; live[i] False = no fresh reading

Uses the same calibration as the browser apps, from apps/receiver/state/ (or MINI_ARM_STATE):
  joints.json      "board:ch" -> "J1".."J6"
  arm_calib.json   "J1" -> {"zero": raw count at the home pose, "sign": +1/-1}
A joint is live only if it has an encoder, a home pose, and a packet in the last STALE_S seconds.
The home pose (every joint 0) is the UR3e's zero pose too: upper arm and forearm straight out and level.
Standard library only.
"""

from __future__ import annotations

import json
import math
import os
import socket
import threading
import time
from pathlib import Path

from . import protocol

STALE_S = 0.5
BUTTON_STALE_S = 0.3
JOINTS = ["J1", "J2", "J3", "J4", "J5", "J6"]
# The mini arm's joint axes vs. the UR3e's (URDF) joint axes, compared in the home pose: J2, J4 and J6 point the
# opposite way, so the same physical turn is a negative angle on the UR3e. Same signs as the arm-viewer app.
UR3E_SIGN = [1, -1, 1, -1, 1, -1]
DEFAULT_STATE = Path(__file__).resolve().parents[3] / "apps" / "receiver" / "state"


def wrap_counts(c: int) -> int:
    """-2048..2047"""
    return (c % protocol.COUNTS + protocol.COUNTS + protocol.COUNTS // 2) % protocol.COUNTS - protocol.COUNTS // 2


class Leader:
    def __init__(self, state_dir: str | Path | None = None, port: int = 0, background: bool = True):
        """background=False: no thread; packets are read whenever angles are asked for. Use that inside a busy
        main loop (Isaac Sim), where a background thread runs too rarely and packets pile up and drop."""
        self.state_dir = Path(state_dir or os.environ.get("MINI_ARM_STATE") or DEFAULT_STATE)
        self._lock = threading.Lock()
        self._latest: dict[str, tuple[int, int, float]] = {}  # "board:ch" -> (raw, status, time)
        self._boards: dict[str, dict] = {}                     # board -> {seq, lost, got, rssi, ip}
        self._last_hello = 0.0
        self._button: dict[str, tuple[bool, float]] = {}  # board -> (pressed, time)
        self._mapping: dict[str, str] = {}
        self._calib: dict[str, dict] = {}
        self._mtimes: tuple = ()
        self._reload()
        # port 0: a port of our own. Boards send to the port our hello came from, so several programs on one
        # computer (sim + real-arm follower) each get every packet. Sharing one port, each got only some boards.
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # A big buffer: in a busy host (Isaac Sim) this thread runs late, and a small buffer drops packets.
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 << 20)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self._sock.bind(("", port))
        self._background = background
        if background:
            threading.Thread(target=self._listen, daemon=True).start()
            threading.Thread(target=self._hello_loop, daemon=True).start()
        else:
            self._sock.setblocking(False)

    def _reload(self) -> None:
        """Re-read the calibration files when they change (set from the 3D page)."""
        files = [self.state_dir / "joints.json", self.state_dir / "arm_calib.json"]
        mtimes = tuple(f.stat().st_mtime if f.exists() else 0 for f in files)
        if mtimes == self._mtimes:
            return
        self._mtimes = mtimes
        load = lambda f: json.loads(f.read_text()) if f.exists() else {}
        joints, calib = load(files[0]), load(files[1])
        with self._lock:
            self._mapping = {j: k for k, j in joints.items() if j in JOINTS}  # "J1" -> "board:ch"
            self._calib = calib

    def _listen(self) -> None:
        while True:
            self._take(*self._sock.recvfrom(512))

    def _hello_loop(self) -> None:
        while True:
            self.hello()
            time.sleep(protocol.HELLO_EVERY_S)

    def hello(self) -> None:
        """Ask every board to send straight to us (acknowledged WiFi, far fewer drops): by broadcast, so boards
        already sending only to another receiver find us too, and to each board heard (broadcasts can drop)."""
        self._last_hello = time.time()
        with self._lock:
            ips = {b["ip"] for b in self._boards.values() if "ip" in b}
        for ip in ["255.255.255.255", *ips]:
            try:
                self._sock.sendto(protocol.HELLO, (ip, protocol.HELLO_PORT))
            except OSError:
                pass

    def poll(self) -> None:
        """Read every packet waiting (background=False)."""
        if time.time() - self._last_hello > protocol.HELLO_EVERY_S:
            self.hello()
        while True:
            try:
                data, addr = self._sock.recvfrom(512)
            except BlockingIOError:
                return
            self._take(data, addr)

    def _take(self, data: bytes, addr: tuple) -> None:
        p = protocol.parse(data)
        if not p:
            return
        now = time.time()
        with self._lock:
            b = self._boards.setdefault(p.board, {"seq": p.seq, "lost": 0, "got": 0})
            if p.seq > b["seq"]:
                b["lost"] += p.seq - b["seq"] - 1
            b.update(seq=p.seq, rssi=p.rssi, ip=addr[0])
            b["got"] += 1
            if p.button is not None:
                self._button[p.board] = (p.button, now)
            for ch, (raw, status) in p.channels.items():
                if status & protocol.ANSWERED:
                    self._latest[f"{p.board}:{ch}"] = (raw, status, now)

    def mini_angles(self) -> tuple[list[float], list[bool]]:
        """Joint angles of the mini arm (radians, about its own axes, 0 at the home pose), and which are live."""
        self._reload()
        if not self._background:
            self.poll()
        now = time.time()
        q, live = [0.0] * 6, [False] * 6
        with self._lock:
            for i, j in enumerate(JOINTS):
                key, cal = self._mapping.get(j), self._calib.get(j, {})
                reading = self._latest.get(key) if key else None
                if reading is None or "zero" not in cal or now - reading[2] > STALE_S:
                    continue
                q[i] = cal.get("sign", -1) * wrap_counts(reading[0] - cal["zero"]) * 2 * math.pi / protocol.COUNTS
                live[i] = True
        return q, live

    def button(self) -> bool:
        """The follow button (D4 on any board) is pressed, as of a packet in the last BUTTON_STALE_S. No packets
        counts as not pressed, so losing WiFi lets go."""
        if not self._background:
            self.poll()
        now = time.time()
        with self._lock:
            return any(pressed and now - t < BUTTON_STALE_S for pressed, t in self._button.values())

    def ur3e_angles(self) -> tuple[list[float], list[bool]]:
        """The same pose as UR3e joint angles (radians, URDF convention: 0 = straight out), and which are live."""
        q, live = self.mini_angles()
        return [s * a for s, a in zip(UR3E_SIGN, q)], live

    def status(self) -> str:
        _, live = self.mini_angles()  # reads waiting packets first
        with self._lock:
            boards = " ".join(f"{b}:{v['got']}rx/{v['lost']}lost" for b, v in sorted(self._boards.items()))
        return f"live {''.join(j[1] if l else '-' for j, l in zip(JOINTS, live))} | {boards or 'no boards heard'}"


if __name__ == "__main__":  # python3 -m mini_arm.leader: print the UR3e angles 5 times a second
    leader = Leader()
    print(f"calibration from {leader.state_dir}")
    while True:
        q, live = leader.ur3e_angles()
        print(" ".join(f"{'J%d' % (i + 1)}={math.degrees(a):7.1f}" if l else f"J{i + 1}=   --  " for i, (a, l) in enumerate(zip(q, live))),
              "|", leader.status(), flush=True)
        time.sleep(0.2)
