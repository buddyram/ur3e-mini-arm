# Earlier designs

Kept for reference. None of these were printed. The current design is in `../print` and `../cad`.

| Version | What it was |
| --- | --- |
| `v2/` | Round Ø35 housings and capsule links, 608 bearings, one piece per link. Its design brief is `BRIEF-v2.md` |
| `v4/` | One-piece links with pinned shafts and magnet cups |
| `v5/` | Modular: one 40 × 40 mm encoder module (608 bearing) used 7 times plus 8 brackets, including a trigger lever. `make_leader_arm.py` is the Fusion API script that builds it; `README.md` documents it |

The current design replaced v5 with a smaller module (about 31 mm, 8 mm flanged bearing) and drops the trigger
for now.
