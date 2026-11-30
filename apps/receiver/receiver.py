#!/usr/bin/env python3
"""Receive the mini arm's encoder boards over WiFi and serve the browser apps.

    mise run receiver            # listen for the boards
    mise run receiver:fake       # two pretend boards, to try it without hardware

Pages (all on http://127.0.0.1:8766):
    /          live encoders: every board and channel, signal, packet loss, joint names
    /arm       the arm in 3D (mini arm or UR3e), moving with the encoders
    /setup     give a board its WiFi over USB (Web Serial)
    /serial    one encoder over USB, no WiFi needed (Web Serial)

Packet format: docs/architecture/protocol.md. Joint names (joints.json) and the home pose and directions
(arm_calib.json) are saved in apps/receiver/state/, which git ignores. Python standard library only.
"""

import argparse
import json
import math
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "packages" / "py"))  # so it also runs without mise
from mini_arm import protocol  # noqa: E402

PORT = protocol.PORT
STATE = HERE / "state"
JOINTS_FILE = STATE / "joints.json"
CALIB_FILE = STATE / "arm_calib.json"  # per joint: raw reading at the home pose, and direction
APPS = ROOT / "apps"
PAGES = {"/": APPS / "live-encoders", "/arm": APPS / "arm-viewer", "/setup": APPS / "wifi-setup",
         "/serial": APPS / "serial-viewer"}
MESHES = ROOT / "hardware" / "meshes"

lock = threading.Lock()
boards = {}  # "a1b2c3" -> {ip, seq, lost, got, rssi, t_ms, seen, rate, channels: {ch: {raw, status}}}


def load_joints():
    try:
        return json.loads(JOINTS_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


joints = load_joints()  # "a1b2c3:0" -> "J1"


# One socket for both: boards send to the port a hello came from, so hellos go out from the port we listen on.
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
if hasattr(socket, "SO_REUSEPORT"):
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)


def listen():
    s = sock
    s.bind(("", PORT))
    while True:
        data, (ip, _) = s.recvfrom(512)
        p = protocol.parse(data)
        if not p:
            continue
        bid, seq, t_ms, rssi = p.board, p.seq, p.t_ms, p.rssi
        ch = {c: {"raw": raw, "status": st} for c, (raw, st) in p.channels.items()}
        now = time.time()
        with lock:
            b = boards.get(bid)
            if b is None or seq < b["seq"] or seq - b["seq"] > 10000:  # new board, or it restarted
                b = boards[bid] = {"lost": 0, "got": 0, "rate": 0.0, "count": 0, "since": now}
            else:
                b["lost"] += max(0, seq - b["seq"] - 1)
            b["got"] += 1
            b["count"] += 1
            if now - b["since"] >= 1.0:
                b["rate"], b["count"], b["since"] = b["count"] / (now - b["since"]), 0, now
            b.update(ip=ip, seq=seq, t_ms=t_ms, rssi=rssi, seen=now, channels=ch)


def hello():
    """Ask every board to send straight to this computer (protocol.HELLO), once a second: by broadcast, so boards
    already sending only to another receiver find this one too, and to each board heard."""
    s = sock
    time.sleep(0.5)  # bound by listen()
    while True:
        with lock:
            ips = {b["ip"] for b in boards.values()}
        for ip in ["255.255.255.255", *ips]:
            try:
                s.sendto(protocol.HELLO, (ip, protocol.HELLO_PORT))
            except OSError:
                pass
        time.sleep(protocol.HELLO_EVERY_S)


def snapshot():
    now = time.time()
    with lock:
        return {
            "boards": {
                k: {"ip": b["ip"], "rssi": b["rssi"], "rate": round(b["rate"], 1),
                    "lost": b["lost"], "got": b["got"], "age": round(now - b["seen"], 2),
                    "channels": {str(c): v for c, v in b["channels"].items()}}
                for k, b in boards.items()
            },
            "joints": joints,
        }


def fake_boards():
    """Two pretend boards: 3 joints each, each joint swinging at its own speed."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    seq = 0
    while True:
        t = time.time()
        for board in (0xF00001, 0xF00002):
            chans = {c: (int((180 + 120 * math.sin(t * (0.3 + 0.2 * c) + board % 7)) / 360 * protocol.COUNTS),
                         protocol.ANSWERED | protocol.MAGNET_OK) for c in range(3)}
            s.sendto(protocol.build(board, seq, int(t * 1000), -55, chans), ("127.0.0.1", PORT))
        seq += 1
        time.sleep(0.01)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path in PAGES:
            self.send_file(PAGES[self.path] / "index.html", "text/html; charset=utf-8")
        elif self.path.startswith("/meshes/") and self.model_file(MESHES, self.path[8:]):
            f = self.model_file(MESHES, self.path[8:])
            types = {".json": "application/json", ".dae": "model/vnd.collada+xml"}
            self.send_file(f, types.get(f.suffix, "application/octet-stream"))
        elif self.path == "/calib":
            body = CALIB_FILE.read_bytes() if CALIB_FILE.exists() else b"{}"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            try:
                while True:
                    self.wfile.write(f"data: {json.dumps(snapshot())}\n\n".encode())
                    self.wfile.flush()
                    time.sleep(0.05)
            except (BrokenPipeError, ConnectionResetError):
                pass
        else:
            self.send_error(404)

    @staticmethod
    def model_file(model, rel):  # a file inside hardware/meshes/ (subfolders allowed), never outside it
        f = (model / rel).resolve()
        return f if f.is_file() and model.resolve() in f.parents else None

    def send_file(self, path, ctype):
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):  # the pages save joint names (/joints) and the arm's home pose and directions (/calib)
        global joints
        if self.path == "/calib":
            try:
                new = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                assert isinstance(new, dict)
            except Exception:
                return self.send_error(400)
            STATE.mkdir(exist_ok=True)
            CALIB_FILE.write_text(json.dumps(new, indent=2, sort_keys=True) + "\n")
            self.send_response(204)
            self.end_headers()
            return
        if self.path != "/joints":
            return self.send_error(404)
        try:
            new = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            assert isinstance(new, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in new.items())
        except Exception:
            return self.send_error(400)
        new = {k: v.strip() for k, v in new.items() if v.strip()}
        with lock:
            joints = new
        STATE.mkdir(exist_ok=True)
        JOINTS_FILE.write_text(json.dumps(new, indent=2, sort_keys=True) + "\n")
        self.send_response(204)
        self.end_headers()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fake", action="store_true", help="add two pretend boards")
    ap.add_argument("--http", type=int, default=8766, help="page port (default 8766)")
    a = ap.parse_args()
    threading.Thread(target=listen, daemon=True).start()
    threading.Thread(target=hello, daemon=True).start()
    if a.fake:
        threading.Thread(target=fake_boards, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", a.http), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"listening for encoder boards on UDP {PORT}; pages at http://127.0.0.1:{a.http} "
          f"(/ live, /arm 3D, /setup WiFi, /serial USB)", flush=True)
    try:
        while True:
            time.sleep(2)
            snap = snapshot()["boards"]
            if not snap:
                print("no boards yet", flush=True)
            for k, b in sorted(snap.items()):
                angles = " ".join(f"{joints.get(f'{k}:{c}', 'ch' + c)}={v['raw'] * 360 / 4096:5.1f}"
                                  for c, v in sorted(b["channels"].items()))
                state = "LOST" if b["age"] > 1 else f"{b['rate']:.0f}/s"
                print(f"{k} {b['ip']:>15} {state:>6} rssi {b['rssi']:>4} lost {b['lost']:>5} | {angles}", flush=True)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
