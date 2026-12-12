# Cafe seating clearance

Saved 2026-11-11. Replaced six scattered tables and fifteen chairs with three
wall-side tables and six chairs. Existing authored furniture and materials are
reused. Cup placements follow the retained tables. Cafe generation uses
Tools/veridant_cafe_seating.py, and table-service generation shares the layout.

Scoped building variant removes only the six old table meshes/colliders and
five cafe chair imports. Original building resources remain available. Other
render imports and collision shapes are retained. Native compilation and ten
standing-body sweep segments passed, including an 80-inch-wide central aisle.
Live sprint movement remains unverified.

Evidence, source guards and original component snapshots are under
output/veridant/cafe-seating-clearance. Native in-editor scripts applied the
model and cup transforms before saving the scene. These scripts have no
automatic undo.
