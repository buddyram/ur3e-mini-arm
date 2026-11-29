# Overview

```
encoders ──I2C──► encoder-node (ESP8266) ──UDP broadcast──► receiver ──HTTP + Server-Sent Events──► browser apps
```

## Encoder node (firmware)

`apps/encoder-node` runs on every board. 100 times a second it reads each channel's AS5600 (status byte and
12-bit raw angle in one 3-byte I2C read), and sends one UDP packet to the local network's broadcast address.
Each channel has its own SDA/SCL pair, and the I2C peripheral is re-pointed at each pair in turn.

Over USB it also prints a line of all channels 20 times a second (for the serial viewer), a status line once a
second, and takes commands to set the WiFi (`ssid`, `pass`, `status`, `scan`, `forget`).

## Packets

18-byte header (magic `LA`, version, board id, sequence number, board clock, RSSI, count) plus 4 bytes per
channel. Full layout: [protocol.md](protocol.md). Decoder: `packages/py/mini_arm/protocol.py`.

## Receiver

`apps/receiver/receiver.py`, standard-library Python. One thread receives packets and keeps, per board: the
latest channels, packets per second, lost packets (from sequence gaps; a sequence going back means the board
restarted, and starts the counts over) and signal. An HTTP server on 127.0.0.1 serves:

- the apps' pages and the meshes in `hardware/meshes/`;
- `/events`: a Server-Sent Events stream of everything, 20 times a second;
- `/joints` and `/calib`: the joint names and the home pose and directions, saved in `apps/receiver/state/`.

## Joint mapping

A board knows only its channels. The laptop keeps `board:channel → joint`, the raw reading at the home pose,
and a direction per joint. The angle of joint *j* is `sign_j × wrap(raw − zero_j) × 2π / 4096`.

## Arm viewer

three.js. The mini arm is 7 STL links, nested so that turning link *i* about joint *i*'s axis carries
everything after it. The UR3e is built from Universal Robots' own URDF numbers (joint origins and mesh offsets)
and their meshes. Its joint axes point the other way from the mini's on some joints, so the viewer flips those,
and the same angles move both arms the same way.

## Next: robot and simulator

Planned: a ROS 2 node turns the joint angles into targets for **MoveIt Servo**, which checks every step for
collisions (arm, hand, table) before the UR3e driver moves the arm. Isaac Sim's ROS 2 bridge drives a simulated
UR3e from the same topics. Safety rules: start only when the leader is within a few degrees of the robot, move
only while a button is held, cap the speed, and stop if packets stop.
