# 0004. Joint mapping and calibration live on the laptop

- **Status:** Accepted
- **Date:** 2026-11-29

## Context
Which board and channel carries which joint, the reading at the home pose, and each joint's direction all
change while building and rewiring the arm.

## Decision
The boards report raw channels only. The receiver keeps `board:channel → joint` and per-joint `zero` and `sign`
in `apps/receiver/state/`, set from the apps (dropdowns, Set home pose, ⇄).

## Consequences
- Every board runs the same firmware; swapping or rewiring needs no reflash.
- A new encoder takes the lowest free joint automatically, then gets corrected in the 3D view.
- The calibration belongs to one computer (git ignores it). The robot-side program must read the same files.
