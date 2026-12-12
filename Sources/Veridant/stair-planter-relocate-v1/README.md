# Grand stair approach planter relocation

Moved existing planter 180 inches east, from plan bounds (220..316,202..276)
to (400..496,202..276), against the wall beside the staircase. Tree, soil,
herbs, mesh-mounted fixtures, uplight and step light moved together. Active
garden-without-pavilion dressing and its canonical counterpart have their
planter faces and collision box relocated. Original resources retained under
`output/veridant/stair-planter-relocate-v1/original`.

Added four previously wall-backed stone faces, now exposed at the new location.
Filled paving under the original footprint. Generator constants, tree position,
planting offsets and planter faces updated so regeneration retains relocation.
Native editor scene saved and original camera/display restored.

Five 32 by 32 by 64-inch player-box sweeps across the cleared approach from
world x150 to260, at y -245,-270,-295,-320,-350 and z2, passed without collision.
Downward trace confirms existing floor collision at z0 beneath old footprint.
Live sprint and stair traversal remain untested.

Matching actual editor captures in
`output/veridant/stair-planter-relocate-v1/comparison.png`.
