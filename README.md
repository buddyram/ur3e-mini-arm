# UR3e Mini Arm

**A 3D-printed, 0.4-scale copy of the Universal Robots UR3e that you move by hand, to drive a real UR3e.** A magnetic encoder in every joint reads its angle, two
small WiFi boards stream the angles to your computer, and a set of small apps show the arm moving in 3D, live.
Next, the same angles will drive a real UR3e and a simulated one in NVIDIA Omniverse (Isaac Sim), with MoveIt
keeping it out of collisions.

It's a leader arm for teleoperation, in the spirit of [GELLO](https://wuphilipp.github.io/gello_site/), built
from cheap parts: AS5600 magnetic encoders (about $2 each), ESP8266 boards, small flanged bearings, and printed
brackets.

> **Status: early, and working on the bench.** Four of six joints are wired and stream over WiFi to the 3D viewer.
> Known issues are listed in [docs/status](docs/status/2026-11-29.md). The wrist side is mirrored compared with a
> real UR3e: fix that before printing parts C–G.

## What's in here

```
apps/                 things you run
  encoder-node/         firmware for the WiFi boards (ESP8266): reads up to 3 encoders, broadcasts the angles
  receiver/             laptop program: listens for the boards and serves the browser apps below
  arm-viewer/           the arm in 3D (the mini arm, or Universal Robots' UR3e model), moving with the encoders
  live-encoders/        every board and encoder: angle, magnet, WiFi signal, packet loss; name the joints
  wifi-setup/           give a board its WiFi name and password over USB
  serial-viewer/        one encoder over USB with no WiFi: dial, plot, noise, health checks
  as5600-bench-*/       bench-test firmware for a single encoder (ESP8266 or ESP32-S3)
packages/py/mini_arm/ shared Python: the boards' packet format
hardware/             everything physical
  print/                printable parts, 3MF (brackets A–G, encoder module parts)
  cad/                  the whole arm as STEP and as a Fusion archive (.f3d)
  meshes/               per-link meshes for the apps and simulators (mini arm; UR3e from Universal Robots)
  electronics/          AS5600 pinout, magnet placement, wiring
  archive/              earlier designs (v2, v4, v5)
docs/                 setup guides, architecture, decisions (ADRs), status notes
```

## Quick start

You need [mise](https://mise.jdx.dev), [arduino-cli](https://arduino.github.io/arduino-cli/) and Python 3.10+.

```bash
mise run setup:arduino        # once: the ESP8266 board package
mise run receiver:fake        # try the apps with two pretend boards, no hardware needed
```

Open http://127.0.0.1:8766/arm to see the arm move.

With real hardware:

1. Build an encoder module and wire it to a NodeMCU board: [docs/setup/01-electronics.md](docs/setup/01-electronics.md).
2. Flash the board and give it your WiFi: [docs/setup/02-firmware-and-wifi.md](docs/setup/02-firmware-and-wifi.md).
3. Run `mise run receiver`, open the apps, set the home pose:
   [docs/setup/03-receiver-and-apps.md](docs/setup/03-receiver-and-apps.md).

`mise tasks` lists every command.

## How it works

```
 AS5600 encoder ──I2C──┐
 AS5600 encoder ──I2C──┼─ NodeMCU (ESP8266) ──WiFi, UDP broadcast, 100 Hz──┐
 AS5600 encoder ──I2C──┘                                                    │
                          second NodeMCU, up to 3 more encoders ────────────┤
                                                                            ▼
                     receiver (laptop) ── joint names, home pose, directions ── browser apps (3D, live, setup)
                                       └─ next: ROS 2 → MoveIt Servo → UR3e, and Isaac Sim
```

- Every AS5600 has the same I2C address, so each encoder gets its own pair of pins. A board takes up to 3
  encoders, so two boards cover all 6 joints.
- The boards don't know which joint they are. The laptop maps each board and channel to a joint, so a board can
  be swapped or rewired without reflashing.
- Packets are a small, fixed binary format with a counter, so the laptop counts lost packets and spots a board
  restarting: [docs/architecture/protocol.md](docs/architecture/protocol.md).

More: [docs/architecture/overview.md](docs/architecture/overview.md) and the decisions in [docs/adr/](docs/adr/).

## The arm

Every joint sits at the UR3e's DH position × 0.4, with the same axes, so one set of joint angles poses both arms.
Each joint is the same encoder module: a printed housing with an 8 mm flanged bearing, a shaft holding a 5 × 2 mm
diametric magnet over the AS5600 chip, and an output disc. Seven brackets (A–G) join six modules into the arm.
Parts and printing: [hardware/README.md](hardware/README.md). Assembly order matters: [docs/setup/04-assembly.md](docs/setup/04-assembly.md).

## Roadmap

- Fix the wrist side so the arm isn't a mirror image of the UR3e; wire J5 and J6.
- Rebuild the browser apps as React + TypeScript apps.
- Drive a real UR3e through ROS 2 and MoveIt Servo, with collision checking for the arm, the hand and the table.
- An Isaac Sim (Omniverse) twin that follows the leader or mirrors the real arm.
- A trigger on the handle for opening and closing a gripper or hand.
- A project website.

## License

Software: [MIT](LICENSE). Hardware design files: [CERN-OHL-P-2.0](LICENSE-HARDWARE.md). The UR3e meshes in
`hardware/meshes/ur3e/` are Universal Robots' and keep their BSD-3-Clause license.
