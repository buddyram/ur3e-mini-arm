# 03. The receiver and the apps

```bash
mise run receiver          # the real boards
mise run receiver:fake     # two pretend boards, no hardware needed
```

The receiver listens for the boards' UDP broadcasts on port 47600 and serves the apps at http://127.0.0.1:8766.
The laptop must be on the same WiFi network as the boards. The first time a board is heard, macOS may ask
whether Python can accept incoming connections: allow it.

| Page | App | What it does |
| --- | --- | --- |
| `/` | live-encoders | Every board and channel: angle, magnet, packets/s, lost packets, WiFi signal. Name each channel with its joint |
| `/arm` | arm-viewer | The arm in 3D, moving with the encoders. Switch between the mini arm and the UR3e |
| `/setup` | wifi-setup | Give a board its WiFi over USB |
| `/serial` | serial-viewer | One encoder over USB, no WiFi: dial, 10 s plot, noise, coverage, health checks |

`/setup` and `/serial` use Web Serial, so they need Chrome, Edge or Arc. Only one tab or program can hold a
board's USB port at a time.

## Set up the joints in the 3D view

1. **Which encoder is which joint.** New encoders take the lowest free joint (J1, J2, …) in a fixed order. If
   that's wrong, pick the right encoder in a joint's dropdown; the two joints swap.
2. **Home pose.** Hold the arm like the CAD: upper arm and forearm straight out and level, every joint at 0.
   Click **Set home pose**.
3. **Direction.** If a joint turns the wrong way on screen, click its ⇄ button.

Joints without an encoder get a slider. Everything is saved in `apps/receiver/state/` (`joints.json`,
`arm_calib.json`), which git ignores, so each computer keeps its own.
