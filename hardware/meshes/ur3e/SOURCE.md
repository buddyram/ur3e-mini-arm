# UR3e model files

From Universal Robots' ROS 2 description, https://github.com/UniversalRobots/Universal_Robots_ROS2_Description
(branch `rolling`, downloaded 2026-11-29). BSD-3-Clause license, copyright Universal Robots A/S and contributors;
see the LICENSE file in that repository.

- `*.dae`: `meshes/ur3e/visual/`
- `default_kinematics.yaml`: `config/ur3e/` (joint origins)
- `visual_parameters.yaml`: `config/ur3e/` (where each mesh sits on its link)
- `ur_macro.xacro`: `urdf/` (how the links and joints connect)

`apps/arm-viewer/index.html` builds the arm from these numbers (they're copied into it as `UR_JOINTS` and `UR_MESHES`).
