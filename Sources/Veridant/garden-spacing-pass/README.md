# South garden planting clearance pass

Moved the remaining 14 CeDRI grove trees into clear lawn strips. All 19 grove
trees now have explicit root positions in `GARDEN_OLIVE_ROOTS`, indexed by their
original generator seeds. Random height consumption preserved. Tree scales and
rotations retained. Matching baked trunk colliders relocated through native editor
resource registration, with original snapshots retained. Scene saved.

Measured imported mesh vertices up to 36 inches above ground, transformed by
each tree's actual scale and yaw. Tested each root footprint against all 13 source
hedge rectangles and five gravel-route rectangles. Results stored in
`output/veridant/garden-spacing-pass/root-clearance.json`.
Native viewport before/after comparisons in the same folder as `comparison.png`.
