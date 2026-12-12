# East courtyard corner planting

Low L-shaped planted border along both retaining walls, with existing stone
edging, soil material, 27 varied broadleaf shrubs and two trailing ivy assemblies.
Reuses existing project foliage, authored leaf geometry and materials. CodePawl
Asset Index consulted, no external asset imported.

Bed is approximately 24 inches deep against plan e760 and n280. Ends stop at
e550 and n154, clear of the stair approach and existing wall planting. Edging
height is 2.5 inches, shrubs 18 to 22 inches above the soil. Existing wall lamps
remain visible. Single render-only object tagged navskip, with no colliders.

Build with `python Sources/Veridant/east-corner-planting-v1/build.py`, then register
staged assets through the native editor. Source helper and generator placement
are in `Tools/veridant_east_corner_planting.py`. Scene hook in veridant_map.py.
Original foliage and other scene objects retained.

107,480 triangles in the standalone model. Geometry finite/bounds assertions
passed, editor accepted model with IsError=false. Central 32 by 32 by 64-inch
player-box sweep passed without collision. Frame-time and live movement tests
remain outstanding.

Actual matching editor viewport captures in
`output/veridant/east-corner-planting-v1/comparison.png`. Before retaken with this
object temporarily hidden so both captures have matching overlay settings.
Original camera, grid and gizmo flags restored. Scene saved.
