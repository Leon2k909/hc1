# Veridant route clearance

Saved 2026-11-11. Ten double-door openings are 96 inches wide and five are
112 inches wide. Reception and the two courtyard café entrances shift sideways
to maintain corner clearance and align with the colonnade bays. Door leaves,
frames, wall returns, glazing, thresholds and collision follow the openings.
All thirty active leaves spawn open. Garden and lobby swing directions preserve
the adjacent walking lanes.

The lounge sofas, coffee tables and bar move beside the main routes. Café tables
move deeper into their room, the operations lobby desk moves off its approach,
and the operations reading group moves away from the widened garden entrance.
The operations balcony gains a 32-inch cantilever strip with moved planters,
planting, railing and player clips. Its clear walking lane is approximately
100 inches wide. The reflecting pool's west edge moves inward 26.2 inches for
an approximately 100-inch courtyard bypass. Its rocks retain their geometry.

`build.py` stages scoped variants from the guarded, previously active resources.
It splits tall wall triangles and collision boxes at storey boundaries before
changing jamb widths. UVs and authored normals are retained/interpolated, with
normal corrections for the rotated counter and compressed pool surfaces.
Original source assets remain byte-identical. This incremental build and the
saved scene are the active layout. A full `veridant_map.py` scene regeneration
requires reapplying this clearance configuration and its scene edits.

`VeridantRouteNavigation`, attached once to Scene Information, refreshes central
navigation tiles after the runtime cache loads. Door bodies use the existing
`door` exclusion convention. This corrects the cached closed-door barriers.

Native compilation succeeded. Editor checks passed 75 opened-leaf body sweeps,
225 render-mesh aperture rays and 16 route sweeps. A fresh play session, without
manual navigation edits, passed all 75 body sweeps, 16 routes and 15 navigation
links. Test body size is 32 × 32 × 72 inches. Actors and dropped equipment are
excluded from static clearance tests. Full Search and Destroy match balance
remains untested.

Matched live viewport captures, source guards, baseline scene, model/door
bindings and validation receipts live in `output/veridant/route-clearance-snd-v1`.
`comparison.html` displays all ten before/after pairs. Native edit scripts used
no automatic undo. The original scene and original asset variants are retained.
