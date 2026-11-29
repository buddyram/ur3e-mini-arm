# 0001. The mini arm is a UR3e at 0.4 scale, with the same axes

- **Status:** Accepted
- **Date:** 2026-11-29 (the design dates from 2026-11-26)

## Context
The leader arm drives a UR3e by copying joint angles. That only feels right if the two arms have the same
kinematics: the same joint order, axis directions and proportions.

## Decision
Every joint axis line is the UR3e's DH value × 0.4, in the UR3e's base frame with all joints at 0. The parts
are free to look different as long as the axis lines match.

## Consequences
- One set of angles poses both arms; the 3D viewer shows either with the same numbers.
- The scale is fixed by the smallest joint module that fits at the shoulder.
- A mirror image has the same axis lines for J1–J4 but not the wrist, so the checks must compare against UR's
  own model, not only the DH numbers. That's how the wrist-side mirror was found (status 2026-11-29).
