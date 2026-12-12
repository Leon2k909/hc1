# Terrace utility cabinet relocation

Moved existing cabinet from `(130,285,128)` to `(85.5,390,128)`, yaw90,
against the kiosk's side wall at x70. Cabinet rear is x70.5, giving half an
inch of clearance. Doors face outward toward positive X. Original asset reused.

Moved its baked collision box in the dressing ModelDocs to the same location
and orientation. Generator cabinet and collision positions updated in
`veridant_map.cafe_roof`. Existing helper supports a quarter-turn placement,
retaining its original orientation by default for other callers.

Scene saved through native editor. Matching actual viewport before/after in
`output/veridant/kiosk-cabinet-relocation/comparison.png`. Original collision
sources retained under the same output folder.
