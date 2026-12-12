# Reception stair setback trial

Saved editor trial on 2026-11-11. Reception flight moves 48 inches along world
+X, from foot/head X 260/447 to 308/495. Entrance approach grows from nominal
44 to 92 inches. Ceiling opening now spans X 324–495, giving the lower steps
additional headroom. Upper steel frame, eight breakable glass panels and four
player clips follow the revised opening and flight.

The saved Buildings object uses
`models/maps/veridant/reception-stair-setback/buildings.vmdl` for rendering and
collision. Scoped model preserves the existing hall-open collision source.
`build.py` stages from the previous cafe-backbar render model and current
hall-open hulls. Full map regeneration requires incorporating this trial into
the map generator and reception handrail generator.

Native compilation passed with finite model bounds. Three 32 × 32 × 72-inch
box sweeps clear the stair flight at world Y 104, 134 and 164. A 32 × 32 × 64-inch
cross-lobby sweep clears the widened entrance. Floor, ceiling-opening and upper
landing traces passed. Live player traversal remains unverified.

Matched displayed viewport captures, original scene, original model text,
component snapshots and trace receipts live under
`output/veridant/reception-stair-setback`. Scene changes were applied through
native in-editor scripts and saved. The scripts have no automatic undo.

Follow-up repair adds the missing stone fascia at X 324, Y 78–184, Z 112–128.
Two triangles close both visible corner gaps. Native compilation, matched live
viewport captures and all three standing-body sweeps passed after repair.
Evidence is under `output/veridant/reception-stair-setback/slab-edge-fix`.
