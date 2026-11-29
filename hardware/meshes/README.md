# Meshes for the apps and simulators

## `mini-arm/`

One binary STL per rigid link, in mm, in the home pose (every joint at 0), and `arm.json` with each joint's axis
point and direction. A link is everything that moves together: link 0 is the base plate and J1's stator; link *i*
is joint *i*'s rotor, the bracket after it, and the next joint's stator; link 6 is J6's rotor and the handle.
Because every link is stored where it sits in the home pose, a viewer poses the arm by turning each link about
its joint axis, nested from J1 outward (see `apps/arm-viewer/index.html`).

They were exported from the Fusion design (`../cad/mini-arm.f3d`): each part as STL, each encoder module part
moved by its placement in the arm, then merged per link. Re-export them whenever the CAD changes.

## `ur3e/`

Universal Robots' UR3e visual meshes and the parameters that place them, from their ROS 2 description
(BSD-3-Clause; see `SOURCE.md` and `LICENSE`).
