# Courtyard stair and overlapping hall window

Replaced the operations hall window at plan east 570–670, north -336–-320,
height 30–96 with flush masonry. Exterior uses existing stone, interior uses
existing concrete. UV origin matches the original building mesh.

Courtyard stair previously omitted its wall-side faces even though the window
exposed that side. Added missing side, tread-nosing end, rear and underside
faces, plus the missing wall-side landing face. Existing treads and railings
remain in their original positions.

Removed 64 frame/reveal triangles from the current lobby source, four glass
triangles and the corresponding glass collider. A scoped closure model supplies
120 triangles and wall infill collision. Original sources are retained under
`output/veridant/stair-window-side-fix/before-source`. Native editor registered
the staged assets and saved the scene. Generator changes in `veridant_map.ops`
remove this window and generate a closed stair and landing directly.

`build.py` stages the scoped repair and guarded source snapshots. It refuses
to overwrite existing snapshots. `--model-only` rebuilds the closure alone.
`check_blender.py` validates exported faces in background Blender without
changing an interactive scene. Blender 5.3.0 reported 120 triangles, zero
degenerate triangles and zero reversed face normals. Editor wall trace hits
the new collider at world `(-336,-620,63)`.

Matching native window captures show interior, courtyard and reverse angles in
the output folder. Grid and gizmos temporarily hidden, then restored with the
original viewport camera. No lighting or post-processing changes. Match walking
was not tested.
