# Operations reading area

User requested removal of duplicate reception desk and replacement with tables
and chairs. Removed 70 desk render faces from the current lobby mesh and the
desk collision box from both building ModelDocs through native editor file
registration. Removed the operations screen and staff stool from the scene.
Their reusable source models remain available.

Two existing detailed Cerro Blanco bistro tables at `(-555,-55,0)` and
`(-555,65,0)`. Four matching teak chairs at x -586 and -524, facing each table.
Magazine stacks rest at tabletop z29.5. Tables and chairs have static box
colliders. Existing wall clock retained.

Removed the hall counter generator call. Furniture placements persist through
`Tools/veridant_waiting_area.py`. Unrelated lobby mesh records preserved byte
for byte. Original desk mesh and ModelDocs retained in
`output/veridant/reading-area-v1/before-source` for reuse or restoration.

Initial collision-node removal left a redundant comma, causing ModelDoc reload
failure. Fixed both documents, confirmed the restored room in the live viewport,
and retook the after capture. Matching real editor comparison is
`output/veridant/reading-area-v1/comparison.png`.
