# Leader arm (mini UR3e) v5: one encoder module + brackets

A 0.4-scale model of the UR3e's kinematics, held and moved by hand; the real arm copies each joint (GELLO-style,
but with AS5600 magnetic encoders on 608 bearings instead of Dynamixels). v5 is modular: **one encoder module,
built 7 times, joined by 8 simple brackets.** Built by `make_leader_arm.py` (a Fusion API script: open a new
design, call `run`, then `export_prints(folder)`); `v5/` has the STLs, already turned the way they print, and a
STEP of the whole arm in the design pose. `BRIEF.md` is the hand-off for a reviewer. (`v4/` is the previous,
one-piece-links design; `v2/` is older; v1 is in git history.)

In Fusion the script builds components: one per bracket (A-H), and a single `Encoder module` component (holding
`M1 body`, `M2 hub`, `M3 magnet cup`, `M4 cap`) that is placed 7 times, so editing the module once changes every
joint.

Every joint position is the UR3e DH value x 0.4 (mm): J2 axis height d1 60.7, upper arm a2 97.4, forearm a3 85.3,
J5 axis offset d4 52.4, J6 axis drop d5 34.1, flange offset d6 36.8. Design pose = UR3e all joints 0 (upper arm
and forearm straight out, horizontal).

## The encoder module (x7)

A 40 x 40 x 21 mm block with a Ø36 output disc on the front. Four printed parts:

| File | Part | What it does |
| --- | --- | --- |
| `M1_module_body_x7` | body | 608 bearing seat; the bearing goes in from the back against a front lip |
| `M2_module_hub_x7` | hub | output disc + Ø7.9 shaft through the bearing |
| `M3_module_magnet_cup_x7` | magnet cup | sits behind the bearing; holds the 5 x 2 mm magnet (Ø5.2 x 2.2 pocket) 1.4 mm from the chip |
| `M4_module_cap_x7` | cap | holds the AS5600 board (23.8 x 23.8 x 1.7 pocket) on the back of the body |

Plus, per module: 1 bearing, 1 AS5600 board + magnet, 5 heat-set inserts (1 in the cup, 4 in the body's back
corners), 1 M3 x 16 and 4 M3 x 8 screws.

Three hole patterns are all a bracket ever uses (all M3 heat-set inserts):

- **DISC**: on the hub's face, 8 holes on a 24 mm circle (every 45°; a bracket uses 4).
- **BACK**: the 4 corner holes, 30 x 30 mm. The same screws hold the cap, so a part bolted to the back goes on
  top of the cap with longer screws.
- **SIDE**: on each of the 4 side faces, 4 holes: 18 mm apart across the face, 4.5 and 13.7 mm behind the front.

Assemble one module: melt the inserts in (cup; body back corners; the side and disc holes you will use) → press
the bearing into the body from the back → hub in from the front → cup on the shaft end from the back → M3 x 16
through the middle of the hub's disc into the cup, holding the cup still with a flat screwdriver in its slot
(snug; the hub must still turn freely) → glue the magnet into the cup → board into the cap, chip toward the
magnet, wires out of the side window (solder wires to the pads: the pin header does not fit) → cap on with four
M3 x 8. **Measure your AS5600 board and magnet first**: if they differ from the numbers above, change `BOARD`,
`BOARD_T`, `MAG_R`, `MAG_D`, `CHIP` at the top of the script and re-run.

## The brackets

| File | From → to | Screws |
| --- | --- | --- |
| `A_base_plate` | table → back of the J1 module | 4x M3 x 10 from underneath (through the J1 cap) |
| `B_shoulder_cradle` | J1 hub (DISC) → J2 body (SIDE, both sides) | 4 + 8x M3 x 8 |
| `C_upper_arm_bar` | J2 hub (DISC) → back of J3 | 4x M3 x 8, 4x M3 x 16 |
| `D_forearm_bar` | J3 hub (DISC) → back of J4 | 4x M3 x 8, 4x M3 x 16 |
| `E_wrist_1_cradle` | J4 hub (DISC) → J5 body (SIDE, both sides) | 4 + 8x M3 x 8 |
| `F_wrist_2_cradle` | J5 hub (DISC) → J6 body (SIDE, both sides) | 4 + 8x M3 x 8 |
| `G_handle` | J6 hub (DISC) → trigger body (SIDE, underneath) | 4x M3 x 8, 4x M3 x 10 |
| `H_trigger_lever` | trigger hub (DISC) | 4x M3 x 8 |

For a cradle, screw its floor to the hub first, then slide the next module between the walls. The trigger lever
has a paddle to squeeze toward the grip (30° of travel) and a tail that rests on the other side of the grip when
the paddle is open; loop a rubber band round the tail and the grip as the return spring. One wall of the wrist 2
cradle runs on past the J6 hub: an M3 x 6 screwed into the side of the handle's foot hits it, so J6 stops after
about ±165°.

## Hardware (checked against the Tracc inventory; quantities on hand not checked)

- 7x 608RS bearing; 7x AS5600 module + magnet (4 on hand: one more 4-pack needed); 1x ESP32-S3 DevKit.
- 91x M3 x 4 mm x OD 5 brass heat-set insert (HAPRIC M3x5x4 / Pofsnnx M3x4x5).
- REV M3 hex cap screws (5.5 mm hex head, nut driver): 76x M3 x 8, 8x M3 x 10, 15x M3 x 16, 1x M3 x 6.
  Sunk heads sit in 9 mm recesses so the nut driver fits. The recesses are sized for these 2 mm heads: a 3 mm
  socket head would stand proud in the hub and the base plate.
- Thin wire, a few rubber bands, 4x M4 screws or clamps for the base.
- AS5600 analog OUT -> one ESP32 ADC pin each (they share I2C address 0x36, so no I2C bus); 3.3 V and GND to all.

## Print

Every part has one flat face to print on and needs **no supports**. Open the STL, do not rotate it, slice.
PLA or PETG, 0.2 mm layers, 4 walls, 25-40 % infill. Largest part: the upper arm bar, 135 x 40 x 21 mm. What
hangs in the air is only the tops of sideways screw holes and the 9 mm bridges over sunk screw heads.

Print one module first (M1-M4) and check: bearing fit, hub shaft through the bearing, inserts in their holes
(modelled Ø4.2), board in the cap.

## Range of motion (checked in CAD, 10° steps from the design pose, one joint at a time)

J2 from 30° below horizontal up and over to 210° · J3 -110°..+140° · J5 -90°..+110° · trigger 30° ·
J6 about ±165° (stop screw; calculated) · J1 and J4 unlimited. The limits are parts touching each other.

## Known limits

- Not printed yet: fits are first guesses for a typical FDM printer.
- One bearing per joint (a two-bearing module does not fit under the shoulder at this scale), so J1 and J2 have a
  little more play than v4.
- J1 and J4 have no end stop (the AS5600 wraps every 360°; the software unwraps it): watch the wires.
- Gravity: without a rubber band from the post on the shoulder cradle to the post on the upper arm bar the arm
  drops when let go. Each hub also has a ring recess for an optional felt friction washer.
