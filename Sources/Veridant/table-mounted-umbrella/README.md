# Table-mounted terrace umbrella

Moved furled umbrella from world `(470,-30)` to table centre `(380,-110)`.
Retained original red canopy, ribs and height. Removed separate weighted base
and its collision. Pole now starts at tabletop z157.5, with a fitted steel collar.
Existing table pedestal supports the visual assembly.

Moved canopy mesh and removed the exact 96 old metal triangles from lobby mesh.
The remaining 272 fixture metal triangles belong to canopy ribs and moved with
the canopy. Imported new pole/collar hardware through native editor.
`umbrella_closed` now supports table mounting, used at this placement by map
generator. Existing standalone mode remains default for other callers.

Original asset snapshots and matching actual viewport comparison in
`output/veridant/table-mounted-umbrella`. Scene saved.
