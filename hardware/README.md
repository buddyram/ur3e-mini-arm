# Hardware

The current design is a 0.4-scale UR3e: six identical encoder modules joined by seven brackets.

| Folder | What |
| --- | --- |
| [`print/`](print/) | Printable parts as 3MF: `brackets/` (A–G, one each) and `module/` (four parts, ×6). `module/reference/` holds models of the bought parts (board, bearing) and the assembled module, for checking fits. Don't print those. |
| [`cad/`](cad/) | The whole arm: `mini-arm.step` (any CAD program) and `mini-arm.f3d` (Fusion archive, with the components) |
| [`meshes/`](meshes/) | Meshes the apps and simulators load: `mini-arm/` (one STL per moving link + joint axes), `ur3e/` (Universal Robots' model) |
| [`electronics/`](electronics/) | AS5600 pinout and magnet placement drawings (open the HTML files in a browser), wiring |
| [`archive/`](archive/) | Earlier designs: v2, v4, v5 (with v5's Fusion build script) |

## Geometry

Units mm, in the UR3e's base frame with every joint at 0 (upper arm and forearm straight out and level).

| Joint | Axis point (stator bottom) | Axis |
| --- | --- | --- |
| J1 | (0, 0, 0) | +Z |
| J2 | (0, 8.6, 60.74) | +Y |
| J3 | (−97.42, 30.76, 60.74) | −Y |
| J4 | (−182.7, 8.6, 60.74) | +Y |
| J5 | (−182.7, 52.42, 70.41) | −Z |
| J6 | (−182.7, 67.1, 26.6) | +Y |

The axis lines are the UR3e's (d1 151.85, a2 243.55, a3 213.2, d4 131.05, d5 85.35, d6 92.1 mm) × 0.4.
**Known issue:** the UR3e's wrist offsets go to −Y, and these go to +Y, so the arm is a mirror image of a UR3e
from J3 on. J1–J4 still map one-to-one; fix it before printing C–G ([status](../docs/status/2026-11-29.md)).

## The encoder module (×6)

About 31 × 31 mm and 22 mm tall. The axis is at the centre of the square.

| Part | Side | What it does |
| --- | --- | --- |
| `housing` | stator | holds the AS5600 board and the bearing plate; 4 corner holes (Ø3.3 at ±8 mm) bolt it to a bracket and hold the board |
| `bearing_plate` | stator | holds the bearing above the board |
| `shaft_magnet_holder` | rotor | shaft through the bearing; the 5 × 2 mm magnet sits in its end, over the chip |
| `output_disc` | rotor | Ø30 disc: 2 heat-set insert holes (Ø4.4 at ±8.5 mm) and a Ø3.3 centre screw hole for the next bracket |

Bought parts per module: one goBILDA 1611-0514-4008 flanged bearing (8 mm bore), one AS5600 board with its
5 × 2 mm diametric magnet (the kit's), two M3 heat-set inserts, M3 screws. Check screw lengths against the CAD.

The stator's floor has two wire slots, and every bracket has matching windows under the module.

## Brackets

| Part | Joins |
| --- | --- |
| `a_base_plate` | table → J1 stator. 80 × 80 mm, Ø4.5 corner holes at ±33 mm for the table |
| `b_shoulder_cradle` | J1 output disc → J2 stator |
| `c_upper_arm` | J2 output disc → J3 stator |
| `d_forearm` | J3 output disc → J4 stator |
| `e_wrist_1` | J4 output disc → J5 stator |
| `f_wrist_2` | J5 output disc → J6 stator |
| `g_handle` | J6 output disc → the grip (Ø22 × 60 mm, finger grooves) |

All brackets are 5 mm thick. On every bracket, the face with **2 small holes and a Ø7 hole between them** bolts
to an output disc. The face with **4 holes in a 16 mm square and 2 slots** holds the next module. E and F are
the same shape, within 0.3 mm.

## Printing

The 3MF files are exported in the orientation the parts have in the arm. In the slicer, lay each part on its
largest flat face. PLA or PETG, 0.2 mm layers, 3–4 walls, 25–40 % infill. Print one module first and check the
bearing fit and the board in the housing.

## Electronics

Per joint: one AS5600 board (WWZMDiB or similar: VCC, OUT, GND on one side; DIR, SCL, SDA, GPO on the other).
Per 3 joints: one NodeMCU v2 (ESP8266, CP2102 USB). Wiring: [docs/setup/01-electronics.md](../docs/setup/01-electronics.md).
