# 04. Assemble the arm

Build it joint by joint from the base up, **not** as six finished modules joined afterwards. The four screws that
hold each encoder board are also the screws that hold the module to the bracket below it, and they sit inside the
housing. Once the bearing plate is on, you can't reach them.

Order: **A → J1 → B → J2 → C → J3 → D → J4 → E → J5 → F → J6 → G**

## First, for all six modules

| | |
| --- | --- |
| Inserts | 2 M3 heat-set inserts into each output disc, from the top face |
| Magnets | Glue one into the pocket in the bottom end of each shaft |
| Bearings | Press one into each bearing plate |

## Then each joint

1. Set the **housing** on its bracket (A for J1), wire slot over the bracket's window.
2. **Board** into the housing, chip up. Wires out through the slot.
3. **4× M3×16** down through board, housing floor and bracket. Nuts underneath.
4. **Shaft** up through the bearing from below (its collar stops against the bearing).
5. **Bearing plate** onto the housing: 4× M3×10 into the housing walls.
6. **Output disc** onto the shaft's hex. 1× M3×6 through its centre into the shaft.
7. **Next bracket** onto the disc: 2× M3×8 into the inserts. Its other face takes the next housing: back to 1.

Base plate A bolts to the table with 4× M4.

## Screws per joint

From the CAD's stack heights: 4× M3×16 + 4 nuts, 4× M3×10, 1× M3×6, 2× M3×8. About 66 screws and 24 nuts for six
joints.

## Check before printing all six

- **Magnet pocket:** the shaft's pocket is Ø4.15 × 2.3 mm. Make sure your magnet fits.
- **Insert holes:** 3.5 mm deep. A 4 mm-long insert stands 0.5 mm proud and stops the bracket sitting flat;
  push it in flush, sand it, or use shorter inserts.
- **Bearing:** designed around the goBILDA 1611-0514-4008 (5 mm wide). An MF148ZZ (4 mm wide) also fits the seat;
  test-fit one.
