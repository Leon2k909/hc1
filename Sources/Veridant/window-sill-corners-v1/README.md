# Operations courtyard window lower corners

Extended the existing bottom steel rail one inch at both ends so its outside
edges meet the vertical jambs. Removed the square notches below the jambs.
Changed 24 vertex records in the active lobby mesh through native registration.
Original mesh retained in `output/veridant/window-sill-corners-v1/before.obj`.
All other mesh records preserved. Existing frame material and collision retained.

Corrected horizontal rail extent in `veridant_map.glazing` to span outer jamb
edges on future generation. Current installed edit affects this window's sill.
Native compile completed. Matching actual viewport comparison in the same output
folder as `comparison.png`. User camera and display flags restored.
