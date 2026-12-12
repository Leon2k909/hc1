# Cafe colonnade olive replacement

Replaced the old crossed-card olive in the existing planter with the approved
promenade olive v3. Root position remains `(12.5,233,20.5)`, yaw25, uniform scale
0.66, keeping canopy below the colonnade ceiling. Planter, tan soil and uplight
retained. Existing movement collision retained.

Regenerated the exact old tree fixture and matched all 526 original triangles
by material and vertex positions before removing their face records through
native editor registration. Unrelated mesh records preserved. Original parent
mesh and separate old-tree fixture retained in `output/veridant/cafe-olive-swap-v1`.
Generator removes the baked olive call and places the standalone replacement.

Native building model recompiled. Scene saved. Actual matching viewport before
and after images in the same output folder as `comparison.png`.
