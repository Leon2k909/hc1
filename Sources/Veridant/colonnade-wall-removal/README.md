# Colonnade terminal joint

Removed the rejected three-box wall-return object from the active scene and
generator. Repositioned the existing terminal colonnade pier to the reception
corner, exposing the full cafe end glazing. Pier now spans plan e -218..-200,
n182..216, z0..112, sharing its east face with reception at e -200, n200..216.
The exposed pier face between the glazing and reception is 18 inches wide.

Updated only the 152 active stone-pier vertices and eight lamp vertices in the
existing lobby mesh. Updated the matching collision box in both building
ModelDocs. Moved the existing lamp and its point light to the exposed face.
Source generation matches these bounds in `veridant_map.cafe`.

Original source snapshots and removed wall-return assets retained for reuse.
Scene saved through native editor. Matching actual viewport comparison in
`output/veridant/colonnade-wall-removal/comparison.png`.
