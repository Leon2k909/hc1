# Veridant structural gap repairs

Audited 21 wall specifications, 23 glazed openings and 15 active hinged entrances
from the current generator and native scene. New standalone geometry adds 49
exposed wall-end and structural-side face patches, 90 missing window-corner
blocks, 14 flush doorway floor strips and the one-inch colonnade south joint.
The existing reception floor repair and north colonnade returns remain active.

The reported thin slit beside reception was an omitted end face of the 16-inch
front wall. It is now faced in the same stone. Repair caps subtract neighbouring
solid volumes and retain wall openings. Window corner blocks fill the one-inch
notches left where rails stopped at jamb centres. Floor strips use the adjoining
interior stone, with authored collision ending at the existing floor height.

`Tools/veridant_gap_closures.py` collects current structural definitions without
rewriting the building models. `doorways.json` records the native scene's closed
hinge centres and opening widths for reproducibility. Native world coordinates
are converted to the project's plan axes before building floor geometry.
Generator scene hook persists the standalone asset.

Native import succeeded with IsError=false. All 84 downward checks across the 14
new threshold strips hit the expected floor height. All 42 player-sized sweeps
through the 14 configured open doorways passed. Door colliders were temporarily
placed at their configured startup angles for these checks and restored after.
The lounge courtyard check uses its existing 18-inch threshold step height.
Python syntax checks passed.
The added model has 1,218 triangles. Full live player movement remains untested.

Matching actual editor viewport captures are under
`output/veridant/map-gaps-audit-v1`. Final sheets are `walls-and-frames.png` and
`doorway-floors.png`. Cameras, lighting and display settings match. User's camera
and original overlay flags restored. Scene saved through the native editor.
