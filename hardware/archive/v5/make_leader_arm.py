"""Fusion script: builds the leader arm (0.4-scale UR3e) v5 in the ACTIVE Fusion design.

Run it in Fusion (Utilities > Scripts, or through the Fusion MCP's script runner: the entry point is run(context)).
It deletes everything in the active design and rebuilds it as components (each bracket is one component; the
encoder module is ONE component, with its four parts inside, placed 7 times), then
checks that each part is one solid, each module copy is where its joint is, and no two parts overlap.
Open a NEW empty design first.
export_prints(folder) then writes one STL per part, already turned the way it should lie on the printer, and
reports how much of each part hangs in the air (bridges and overhangs steeper than ~45 deg).

v5 is modular: ONE encoder module, used 7 times, joined by simple brackets.

Encoder module (4 printed parts, 40 x 40 x 21.5 mm + a 36 mm output disc):
  body  square block: 608 bearing seat (bearing goes in from the back against a front lip). Holes for M3
        heat-set inserts: 4 in the back corners (for the cap, or to mount the module by its back), 4 per side.
  hub   output disc + shaft through the bearing; 8 insert holes on a 24 mm circle for whatever it drives.
  cup   magnet cup behind the bearing, with an insert: an M3 x 16 from the hub's face clamps the inner race.
  cap   holds the AS5600 board against the back of the body.
Brackets only ever use three hole patterns: DISC (on a hub), BACK (the 4 corner holes), SIDE (a side face).
Hardware is what is in the Tracc inventory: M3 x 4 x OD 5 brass heat-set inserts and REV M3 hex cap screws
(5.5 mm hex head, 2 mm tall, nut driver), so every sunk head gets a 9 mm recess for the driver.

Units: mm in the constants below (Fusion's API works in cm, hence MM = 0.1).
Frame: UR3e base frame at all joints = 0. J1 axis = +Z through the origin, the arm stretches along -X, the wrist
offsets go +Y, the base plate sits on Z = 0.
"""

import math
import os

import adsk.core
import adsk.fusion

P3 = adsk.core.Point3D.create
V3 = adsk.core.Vector3D.create
MM = 0.1

# ---- UR3e DH (m) and scale -------------------------------------------------------------------------------------
D1, A2, A3, D4, D5, D6 = 0.15185, -0.24355, -0.2132, 0.13105, 0.08535, 0.0921
SCALE = 0.40
S = SCALE * 1000
H1, X3, X4 = D1 * S, A2 * S, (A2 + A3) * S  # J2 height, J3 x, J4 x
Y5, Z6, YF = D4 * S, (D1 - D5) * S, (D4 + D6) * S  # J5 axis y, J6 axis z, flange plane y

# ---- encoder module (mm) ---------------------------------------------------------------------------------------
BRG_R, BRG_W = 11.10, 7.0  # 608 seat: 22.2 dia (0.1 press clearance on radius); bearing width
LIP, LIP_R = 1.2, 9.75  # front lip that keeps the outer race in; its hole clears the inner race + boss
SHAFT_R = 3.95  # hub shaft through the 608's 8 mm bore
BOSS_R = 5.5  # hub boss, touches the inner race only (608 inner ring is ~12.1 dia)
CUP_R = 5.8
PILOT_R, CLEAR_R, HEAD_R = 1.35, 1.7, 4.5  # M3: self-tapping pilot / clearance hole / recess for head + driver
INS_R, INS_D = 2.1, 5.5  # hole for an M3 x 4 x OD 5 heat-set insert (radius, depth)
HEAD_H = 2.0  # REV M3 hex cap screw head height
MAG_R, MAG_D = 2.6, 2.2  # magnet pocket (the kit's magnet is 5 x 2 mm per the listing, diametric; MEASURE it)
CUP = 4.5 + MAG_D  # magnet cup length behind the bearing: insert, then the magnet
GAP = 1.2  # cup end to chip top (the magnet sits ~0.2 below the cup end, so ~1.4 mm real air gap)
CHIP = 1.6  # AS5600 package height above the board
BOARD, BOARD_T = 23.8, 1.7  # AS5600 module pocket (MEASURE the real board)
CLAMP = 3.4  # the body presses on this much of each board corner
REL = 1.4  # room above the board for its other components
CAP_T = BOARD_T + 1.6  # encoder cap thickness
WIRE_W = 12.0  # wire window width
SQ = 40.0  # body is SQ x SQ
HS = SQ / 2
CORNER = 15.0  # BACK pattern: corner holes at (+-15, +-15)
DISC_R = 18.0  # hub disc radius
BOLT_R = 12.0  # DISC pattern: holes on this radius, every 45 deg (brackets use 4 of the 8)
SIDE_A, SIDE_T = 9.0, (4.5, 13.7)  # SIDE pattern: +-9 across the face, 4.5 and 13.7 behind the front face
FGAP, FL = 1.0, 7.0  # gap body face -> hub disc, disc outer face above the body face (disc is 6 thick)

# ---- brackets (mm) ---------------------------------------------------------------------------------------------
WEB = 4.0  # plate / wall thickness
CRADLE = 7.0  # cradle floor thickness (screw heads are sunk into it)
RIB = 6.0  # rib height on the two arm bars
GRIP_R, GRIP_L = 11.0, 70.0  # handle
TRIG_OFF = 30.0  # trigger axis above the grip axis

X, Y, Z, NX, NY, NZ = [1, 0, 0], [0, 1, 0], [0, 0, 1], [-1, 0, 0], [0, -1, 0], [0, 0, -1]


def run(_context: str):
    app = adsk.core.Application.get()
    d = adsk.fusion.Design.cast(app.activeProduct)
    d.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = d.rootComponent
    for o in list(root.occurrences):
        o.deleteMe()
    for f in list(root.features.baseFeatures):
        f.deleteMe()
    d.designIntent = adsk.fusion.DesignIntentTypes.HybridDesignIntentType  # a "part" design cannot hold components
    tb = adsk.fusion.TemporaryBRepManager.get()
    U = adsk.fusion.BooleanTypes

    def add(a, b, k=1.0):
        return [a[i] + k * b[i] for i in range(3)]

    def neg(a):
        return [-x for x in a]

    def cross(a, b):
        return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

    def cyl(p1, p2, r, r2=None):
        return tb.createCylinderOrCone(P3(*[x * MM for x in p1]), r * MM, P3(*[x * MM for x in p2]),
                                       (r if r2 is None else r2) * MM)

    def sph(c, r):
        return tb.createSphere(P3(*[x * MM for x in c]), r * MM)

    def op(a, b, t):
        tb.booleanOperation(a, b, t)
        return a

    def union(*bs):
        r = bs[0]
        for b in bs[1:]:
            op(r, b, U.UnionBooleanType)
        return r

    def cut(a, *bs):
        for b in bs:
            if isinstance(b, (list, tuple)):
                cut(a, *b)
            else:
                op(a, b, U.DifferenceBooleanType)
        return a

    def peg(p1, p2, r=2.5):  # rubber-band post with a ball on the end
        return union(cyl(p1, p2, r), sph(p2, r + 1.0))

    def obox(center, u, w, lu, lw, ln):  # box with sides along u, w and u x w
        return tb.createBox(adsk.core.OrientedBoundingBox3D.create(
            P3(*[x * MM for x in center]), V3(*u), V3(*w), lu * MM, lw * MM, ln * MM))

    def abox(x0, x1, y0, y1, z0, z1):
        x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
        return obox([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], X, Y, x1 - x0, y1 - y0, z1 - z0)

    class Module:
        """One encoder module. O = point on the axis at the body's front face; n = axis, pointing out of the body
        toward the hub; u = side the wires leave from (perpendicular to n).
        Along the axis (t = distance from the front face, negative = into the body):
        0 front face | lip | bearing | tb | magnet cup | tc | air gap + chip | tH board top = body back | cap."""

        tb_ = -(LIP + BRG_W)
        tc = tb_ - CUP
        tH = tc - GAP - CHIP
        length = -tH + CAP_T  # body + cap

        def __init__(s, O, n, u):
            s.O, s.n, s.u = [float(x) for x in O], [float(x) for x in n], [float(x) for x in u]
            s.w = cross(s.n, s.u)

        def at(s, t, du=0.0, dw=0.0):
            return add(add(add(s.O, s.n, t), s.u, du), s.w, dw)

        def dir(s, a):
            return add([x * math.cos(a) for x in s.u], s.w, math.sin(a))

        # ---- the three hole patterns: lists of cylinders to cut out of a bracket (or out of the module itself)
        def disc_holes(s, t0, t1, r, a0=45.0, n=4):  # DISC: t measured like everything else (disc face = FL)
            out = []
            for k in range(n):
                c = s.dir(math.radians(a0 + k * 360.0 / n))
                out.append(cyl(add(s.at(t0), c, BOLT_R), add(s.at(t1), c, BOLT_R), r))
            return out

        def back_holes(s, t0, t1, r):  # BACK: the 4 corner holes
            return [cyl(s.at(t0, i * CORNER, j * CORNER), s.at(t1, i * CORNER, j * CORNER), r)
                    for i in (-1, 1) for j in (-1, 1)]

        def side_holes(s, c, d0, d1, r):  # SIDE: on the face that looks along c; d = distance from the axis
            a = cross(s.n, c)
            return [cyl(add(add(s.at(-t), c, d0), a, k * SIDE_A), add(add(s.at(-t), c, d1), a, k * SIDE_A), r)
                    for t in SIDE_T for k in (-1, 1)]

        # ---- the four printed parts
        def body(s):
            b = obox(s.at(s.tH / 2), s.u, s.w, SQ, SQ, -s.tH)
            cut(b, cyl(s.at(s.tH - 0.5), s.at(-LIP), BRG_R),  # bearing seat + room for the cup, open at the back
                cyl(s.at(-LIP - 0.1), s.at(0.5), LIP_R))  # hole in the front lip
            m = s.tH + REL / 2 - 0.05  # relief over the board: everything but its four corners
            cut(b, obox(s.at(m), s.u, s.w, BOARD, BOARD - 2 * CLAMP, REL + 0.1),
                obox(s.at(m), s.u, s.w, BOARD - 2 * CLAMP, BOARD, REL + 0.1),
                obox(s.at(m, du=(9 + HS + 1) / 2), s.u, s.w, HS + 1 - 9, WIRE_W, REL + 0.1),  # wire window
                s.back_holes(s.tH - 0.1, s.tH + INS_D, INS_R), s.back_holes(s.tH, s.tH + 12.0, CLEAR_R - 0.1))
            for c in (s.u, neg(s.u), s.w, neg(s.w)):
                cut(b, s.side_holes(c, HS - INS_D, HS + 0.1, INS_R), s.side_holes(c, HS - 8.0, HS, CLEAR_R - 0.1))
            return b

        def hub(s):
            h = union(cyl(s.at(FGAP), s.at(FL), DISC_R), cyl(s.at(-LIP), s.at(FGAP + 0.1), BOSS_R),
                      cyl(s.at(s.tb_ + 0.4), s.at(-LIP + 0.1), SHAFT_R))  # 0.4 short so the cup clamps the race
            ring = cyl(s.at(FGAP - 0.1), s.at(FGAP + 1.0), 17.0)  # recess for a felt friction washer (optional)
            cut(ring, cyl(s.at(FGAP - 0.2), s.at(FGAP + 1.1), 14.6))
            return cut(h, cyl(s.at(s.tb_ + 0.3), s.at(FL + 0.1), CLEAR_R),  # clamp screw, from the disc face
                       cyl(s.at(FL - HEAD_H - 0.4), s.at(FL + 0.1), HEAD_R), ring,
                       s.disc_holes(FGAP - 0.1, FL + 0.1, INS_R, 0.0, 8))

        def cup(s):  # magnet cup: insert on the bearing side, magnet on the step behind it, slot to hold it by
            c = cyl(s.at(s.tc), s.at(s.tb_), CUP_R)
            return cut(c, cyl(s.at(s.tc + MAG_D - 0.1), s.at(s.tb_ + 0.1), INS_R),
                       cyl(s.at(s.tc - 0.1), s.at(s.tc + MAG_D), MAG_R),
                       obox(s.at(s.tc + 0.7), s.u, s.w, 2 * CUP_R + 1, 1.6, 1.5))

        def cap(s):
            c = obox(s.at(s.tH - CAP_T / 2), s.u, s.w, SQ, SQ, CAP_T)
            m = s.tH - BOARD_T / 2 + 0.05
            return cut(c, obox(s.at(m), s.u, s.w, BOARD, BOARD, BOARD_T + 0.1),
                       obox(s.at(m, du=(9 + HS + 1) / 2), s.u, s.w, HS + 1 - 9, WIRE_W, BOARD_T + 0.1),
                       s.back_holes(s.tH - CAP_T - 0.1, s.tH + 0.1, CLEAR_R))

    ML = Module.length
    PLATE = H1 - HS - CRADLE - FL - ML  # base plate thickness that puts the J2 axis at the scaled height
    assert PLATE >= 4.5, "the J1 module does not fit under the J2 module"
    j1 = Module([0, 0, PLATE + ML], Z, X)
    j2 = Module([0, 8, H1], Y, Z)
    j3 = Module([X3, 8 + FL - ML, H1], NY, Z)  # elbow faces back toward the base; its back is on the upper-arm bar
    j4 = Module([X4, 8, H1], Y, Z)  # its back is on the forearm bar, which sits on the J3 hub
    j5f = Z6 + HS + CRADLE + FL  # J5 front face height: J6 body + cradle floor + J5 hub
    j5 = Module([X4, Y5, j5f], NZ, Y)
    j6 = Module([X4, YF - FL, Z6], Y, NZ)  # J6 hub face lands on the scaled flange plane
    YG = YF + GRIP_L  # trigger module front face
    T = [X4, YG, Z6 + TRIG_OFF]  # trigger axis runs along the grip, above it
    jt = Module(T, NY, Z)
    yB = 8 + FL  # y of the J2 / J4 hub faces
    yA = j3.O[1] - FL  # y of the J3 hub face
    assert abs(yA - (8 - ML)) < 1e-6

    parts = []  # (name, body, direction that points UP on the printer, STL file name or None)

    # A base plate: the J1 module stands on it (BACK pattern, screws from underneath)
    plate = cyl([0, 0, 0], [0, 0, PLATE], 48)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        cut(plate, cyl([40 * math.cos(a), 40 * math.sin(a), -1], [40 * math.cos(a), 40 * math.sin(a), PLATE + 1], 2.2))
    cut(plate, j1.back_holes(-ML - PLATE - 1, -ML + 1, CLEAR_R), j1.back_holes(-ML - PLATE - 1, -ML - PLATE + 2.4, HEAD_R))
    parts.append(("A base plate", plate, Z, "A_base_plate"))

    # B shoulder cradle: floor on the J1 hub (DISC), two walls on the J2 body (SIDE)
    z0 = PLATE + ML + FL
    cr = union(abox(-HS - WEB, HS + WEB, -18, 13, z0, z0 + CRADLE),
               abox(HS, HS + WEB, 8 - ML + CAP_T, 8, z0, H1 + 14.5), abox(-HS - WEB, -HS, 8 - ML + CAP_T, 8, z0, H1 + 14.5),
               peg([HS + WEB / 2, 2, H1 + 14], [HS + WEB / 2, 2, H1 + 23], 2.0))  # rubber band post (J2 balance)
    cut(cr, j1.disc_holes(FL - 0.1, FL + CRADLE + 0.1, CLEAR_R), j1.disc_holes(FL + 4.0, FL + CRADLE + 0.1, HEAD_R),
        j2.side_holes(j2.w, HS - 0.1, HS + WEB + 0.1, CLEAR_R), j2.side_holes(neg(j2.w), HS - 0.1, HS + WEB + 0.1, CLEAR_R))
    parts.append(("B shoulder cradle (J1 hub > J2 body)", cr, Z, "B_shoulder_cradle"))

    def bar(mh, mb, y0, sgn):  # arm bar: DISC end on hub of mh, BACK end on module mb; web from y0 toward sgn*Y
        xa, xb = mh.O[0], mb.O[0]
        y1, y2 = y0 + sgn * WEB, y0 + sgn * (WEB + RIB)
        b = union(cyl([xa, y0, H1], [xa, y1, H1], DISC_R), abox(xb, xa, y0, y1, H1 - DISC_R, H1 + DISC_R),
                  abox(xb - HS, xb + HS, y0, y1, H1 - HS, H1 + HS))
        for k in (-1, 1):
            union(b, abox(xb + HS + 4, xa, y1 - sgn * 0.1, y2, H1 + k * DISC_R, H1 + k * (DISC_R - WEB)))
        return cut(b, mh.disc_holes(FL - 0.1, FL + WEB + 0.1, CLEAR_R),
                   mb.back_holes(-ML - WEB - 0.1, -ML + 0.1, CLEAR_R))

    # C upper arm bar, D forearm bar
    ua = union(bar(j2, j3, yB, 1), peg([-45, yB + WEB + RIB - 0.1, H1 + DISC_R - WEB / 2],
                                       [-45, yB + WEB + RIB + 8, H1 + DISC_R - WEB / 2], 2.0))
    parts.append(("C upper arm bar (J2 hub > J3 back)", ua, Y, "C_upper_arm_bar"))
    parts.append(("D forearm bar (J3 hub > J4 back)", bar(j3, j4, yA, -1), NY, "D_forearm_bar"))

    # E wrist 1 cradle: floor on the J4 hub (DISC), two walls reach out to the J5 body (SIDE)
    yw = Y5 + SIDE_A + 5.0
    w1 = union(abox(X4 - HS - WEB, X4 + HS + WEB, yB, yB + WEB, H1 - 17, j5f - Module.tH),
               abox(X4 + HS, X4 + HS + WEB, yB, yw, j5f, j5f - Module.tH),
               abox(X4 - HS - WEB, X4 - HS, yB, yw, j5f, j5f - Module.tH))
    cut(w1, j4.disc_holes(FL - 0.1, FL + WEB + 0.1, CLEAR_R),
        j5.side_holes(j5.w, HS - 0.1, HS + WEB + 0.1, CLEAR_R), j5.side_holes(neg(j5.w), HS - 0.1, HS + WEB + 0.1, CLEAR_R))
    parts.append(("E wrist 1 cradle (J4 hub > J5 body)", w1, Y, "E_wrist_1_cradle"))

    # F wrist 2 cradle: floor under the J5 hub (DISC), two walls down onto the J6 body (SIDE);
    #   one wall runs on past the J6 hub as the J6 end stop
    zt, zb, y6 = j5f - FL, Z6 - 13.5, YF - FL + Module.tH
    w2 = union(abox(X4 - HS - WEB, X4 + HS + WEB, Y5 - 14.5, YF - FL, zt - CRADLE, zt),
               abox(X4 - HS - WEB, X4 - HS, y6, YF - FL, zb, zt), abox(X4 + HS, X4 + HS + WEB, y6, YF + 4.5, zb, zt),
               abox(X4 + HS - 2, X4 + HS + WEB, YF - FL - 0.1, YF + 4.5, zt - CRADLE, zt))
    cut(w2, j5.disc_holes(FL - 0.1, FL + CRADLE + 0.1, CLEAR_R), j5.disc_holes(FL + 4.0, FL + CRADLE + 0.1, HEAD_R),
        j6.side_holes(j6.w, HS - 0.1, HS + WEB + 0.1, CLEAR_R), j6.side_holes(neg(j6.w), HS - 0.1, HS + WEB + 0.1, CLEAR_R))
    parts.append(("F wrist 2 cradle (J5 hub > J6 body)", w2, NZ, "F_wrist_2_cradle"))

    # G handle: flared foot on the J6 hub (DISC), grip, and a pad the trigger module sits on (SIDE)
    yT = YG - Module.tH  # trigger body back face
    hd = union(cyl([X4, YF, Z6], [X4, YF + 4, Z6], DISC_R), cyl([X4, YF + 4, Z6], [X4, YF + 11, Z6], DISC_R, GRIP_R),
               cyl([X4, YF, Z6], [X4, yT, Z6], GRIP_R), abox(X4 - 14, X4 + 14, YG, yT, Z6, T[2] - HS))
    cut(hd, abox(X4 - 30, X4 + 30, YG, yT + 5, T[2] - HS, T[2] + 30),  # flat seat for the trigger body
        j6.disc_holes(FL - 0.1, FL + 4.1, CLEAR_R))
    cut(hd, j6.disc_holes(FL + 4.0, FL + 44.0, HEAD_R),  # nut-driver channels down the side of the grip
        jt.side_holes(neg(jt.u), HS - 0.1, HS + 5.1, CLEAR_R), jt.side_holes(neg(jt.u), HS + 5.0, HS + 30.0, HEAD_R),
        cyl([X4 - DISC_R - 0.5, YF + 3, Z6], [X4 - 9.5, YF + 3, Z6], PILOT_R))  # J6 end-stop screw, radial
    parts.append(("G handle (J6 hub > trigger body)", hd, NY, "G_handle"))

    # H trigger lever: plate on the trigger hub (DISC), a paddle bar to squeeze toward the grip, and a tail bar
    #   that rests on the other side of the grip (paddle-open stop; loop a rubber band round tail + grip)
    L, Lt = math.hypot(28.0, 16.0), 28.0
    dv = [-28.0 / L, 0.0, -16.0 / L]  # trigger axis -> paddle
    at_ = math.acos((Lt * Lt + TRIG_OFF ** 2 - (GRIP_R + 4.5) ** 2) / (2 * Lt * TRIG_OFF))
    qv = [math.sin(at_), 0.0, -math.cos(at_)]  # trigger axis -> tail, touching the grip
    ya, yb = YG - FL - WEB, YG - FL  # lever plate slab
    To = [T[0], (ya + yb) / 2, T[2]]
    Pp, Qq = add(To, dv, L), add(To, qv, Lt)
    lever = union(cyl([T[0], ya, T[2]], [T[0], yb, T[2]], DISC_R),
                  obox(add(To, dv, L / 2), dv, Y, L, yb - ya, 6.0), obox(add(To, qv, Lt / 2), qv, Y, Lt, yb - ya, 6.0),
                  cyl([Pp[0], YF + 17, Pp[2]], [Pp[0], yb, Pp[2]], 4.5), sph([Pp[0], YF + 17, Pp[2]], 4.5),
                  cyl([Qq[0], yb - 18, Qq[2]], [Qq[0], yb, Qq[2]], 4.5), sph([Qq[0], yb - 18, Qq[2]], 4.5))
    cut(lever, jt.disc_holes(FL - 0.1, FL + WEB + 0.1, CLEAR_R))
    parts.append(("H trigger lever (trigger hub)", lever, NY, "H_trigger_lever"))

    # ---- put it into the design: one component per bracket, and ONE module component placed 7 times
    def add_part(occs, name, body, up, fname, transform=None):
        occ = occs.addNewComponent(transform or adsk.core.Matrix3D.create())
        comp = occ.component
        comp.name = name
        bf = comp.features.baseFeatures.add()
        bf.startEdit()
        comp.bRepBodies.add(body, bf)
        bf.finishEdit()
        comp.bRepBodies.item(0).name = name
        comp.attributes.add("leader", "up", ",".join(str(x) for x in up))
        comp.attributes.add("leader", "file", fname)
        b = comp.bRepBodies.item(0)
        print("%-40s %6.1f cm3  lumps %d" % (name, b.volume, b.lumps.count))
        return occ, b.lumps.count == 1

    ok = True
    for name, body, up, fname in parts:
        ok = add_part(root.occurrences, name, body, up, fname)[1] and ok

    def placement(j):  # takes the module's own frame (front face centre at 0, axis +Z, wires leave along +X) to joint j
        m = adsk.core.Matrix3D.create()
        m.setWithCoordinateSystem(P3(*[x * MM for x in j.O]), V3(*j.u), V3(*j.w), V3(*j.n))
        return m

    joints = (("J1", j1), ("J2", j2), ("J3", j3), ("J4", j4), ("J5", j5), ("J6", j6), ("trigger", jt))
    m0 = Module([0, 0, 0], Z, X)
    mocc = root.occurrences.addNewComponent(placement(j1))
    mod = mocc.component
    mod.name = "Encoder module"
    for name, body, up, fname in (("M1 body", m0.body(), NZ, "M1_module_body_x7"), ("M2 hub", m0.hub(), NZ, "M2_module_hub_x7"),
                                  ("M3 magnet cup", m0.cup(), NZ, "M3_module_magnet_cup_x7"),
                                  ("M4 cap", m0.cap(), Z, "M4_module_cap_x7")):
        ok = add_part(mod.occurrences, name, body, up, fname)[1] and ok
    moccs = [mocc] + [root.occurrences.addExistingComponent(mod, placement(j)) for _, j in joints[1:]]

    # ---- checks, on the geometry in arm coordinates: brackets as built + the module rebuilt at each joint
    world = [(n, b) for n, b, _, _ in parts]
    for (name, j), occ in zip(joints, moccs):
        mine = [("body", j.body()), ("hub", j.hub()), ("cup", j.cup()), ("cap", j.cap())]
        world += [("module %s %s" % (name, k), b) for k, b in mine]
        # the placed copy must sit exactly where the joint is: compare the overall boxes
        lo, hi = [1e9] * 3, [-1e9] * 3
        for _, b in mine:
            bb = b.boundingBox
            lo = [min(lo[i], v) for i, v in enumerate((bb.minPoint.x, bb.minPoint.y, bb.minPoint.z))]
            hi = [max(hi[i], v) for i, v in enumerate((bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z))]
        plo, phi = [1e9] * 3, [-1e9] * 3
        for c in occ.childOccurrences:  # the placed copy's own bodies, in arm coordinates
            bb = c.bRepBodies.item(0).boundingBox
            plo = [min(plo[i], v) for i, v in enumerate((bb.minPoint.x, bb.minPoint.y, bb.minPoint.z))]
            phi = [max(phi[i], v) for i, v in enumerate((bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z))]
        err = max(abs(a - b) for a, b in zip(lo + hi, plo + phi)) * 10
        if err > 0.15:
            ok = False
            print("MISPLACED module copy %s: off by %.2f mm" % (name, err))
    bad = 0
    for i in range(len(world)):
        for k in range(i + 1, len(world)):
            if not world[i][1].boundingBox.intersects(world[k][1].boundingBox):
                continue
            a = tb.copy(world[i][1])
            tb.booleanOperation(a, tb.copy(world[k][1]), U.IntersectionBooleanType)
            if a.volume * 1000 > 0.01:
                bad += 1
                print("OVERLAP %s / %s: %.2f mm3" % (world[i][0], world[k][0], a.volume * 1000))
    print("%d brackets + %d copies of the module | all single solids and in place: %s | overlaps: %d"
          % (len(parts), len(moccs), "yes" if ok else "NO", bad))
    print("base plate %.1f thick | J2 h %.1f  J3 x %.1f  J4 x %.1f  J5 y %.1f  J6 z %.1f  flange y %.1f (mm)"
          % (PLATE, H1, X3, X4, Y5, Z6, YF))
    app.activeViewport.fit()


def export_prints(out_dir, step_name="leader_arm_v5.step"):
    """Writes one STL per part into out_dir, turned so the printer's bed is z = 0 (just drop it on the plate), and
    the whole arm as a STEP. Prints, per part, its size and the area that hangs in the air: faces that look down
    more steeply than ~45 deg and are not on the bed (short bridges over pockets count here too)."""
    app = adsk.core.Application.get()
    d = adsk.fusion.Design.cast(app.activeProduct)
    root = d.rootComponent
    tb = adsk.fusion.TemporaryBRepManager.get()
    em = d.exportManager
    os.makedirs(out_dir, exist_ok=True)
    em.execute(em.createSTEPExportOptions(os.path.join(out_dir, step_name), root))
    todo = []
    for comp in d.allComponents:
        f = comp.attributes.itemByName("leader", "file")
        if f:
            up = [float(x) for x in comp.attributes.itemByName("leader", "up").value.split(",")]
            todo.append((f.value, up, comp.bRepBodies.item(0)))
    for fname, up, body in sorted(todo, key=lambda t: t[0]):
        t = tb.copy(body)
        m = adsk.core.Matrix3D.create()
        if up[2] < -0.999:
            m.setToRotation(math.pi, V3(1, 0, 0), P3(0, 0, 0))
        else:
            m.setToRotateTo(V3(*up), V3(0, 0, 1))
        tb.transform(t, m)
        bb = t.boundingBox
        m = adsk.core.Matrix3D.create()
        m.translation = V3(-(bb.minPoint.x + bb.maxPoint.x) / 2, -(bb.minPoint.y + bb.maxPoint.y) / 2, -bb.minPoint.z)
        tb.transform(t, m)
        bf = root.features.baseFeatures.add()
        bf.startEdit()
        root.bRepBodies.add(t, bf)
        bf.finishEdit()
        b = bf.bodies.item(0)
        opt = em.createSTLExportOptions(b, os.path.join(out_dir, fname + ".stl"))
        opt.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        opt.sendToPrintUtility = False
        em.execute(opt)
        calc = b.meshManager.createMeshCalculator()
        calc.setQuality(adsk.fusion.TriangleMeshQualityOptions.HighQualityTriangleMesh)
        mesh = calc.calculate()
        c, idx = mesh.nodeCoordinatesAsDouble, mesh.nodeIndices
        hang = bed = 0.0
        for k in range(0, len(idx), 3):
            p = [[c[3 * idx[k + i] + j] * 10 for j in range(3)] for i in range(3)]
            e1, e2 = [p[1][j] - p[0][j] for j in range(3)], [p[2][j] - p[0][j] for j in range(3)]
            nx, ny, nz = e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]
            ar = math.sqrt(nx * nx + ny * ny + nz * nz) / 2
            if ar > 0 and nz / (2 * ar) < -0.72:
                if max(p[0][2], p[1][2], p[2][2]) < 0.05:
                    bed += ar
                else:
                    hang += ar
        bb = b.boundingBox
        print("%-26s %5.0f x %5.0f x %5.0f mm   on the bed %6.0f mm2   hanging %5.0f mm2" % (
            fname, (bb.maxPoint.x - bb.minPoint.x) * 10, (bb.maxPoint.y - bb.minPoint.y) * 10, bb.maxPoint.z * 10,
            bed, hang))
        bf.deleteMe()
