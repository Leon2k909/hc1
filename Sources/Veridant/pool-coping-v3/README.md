# Courtyard pool stone pass

Depot's defined construction edges and restrained surface wear informed this
small Veridant trial. The pool coping now uses a cropped, grout-free Granite
Tile scan by Charlotte Baglioni / Poly Haven, CC0-1.0. ATTRIBUTION.md and the
original PBR maps retain the source and licence details.

The base stones stop 0.8 inches below the cap. Existing recessed mortar provides
a continuous shadow/drip joint below its projecting arris. The stone surface
uses an 18-inch UV repeat and restrained tint variations. Original v2 assets and
previous-pool-detail.py remain retained.

build.py rebuilds the pool, applies the current route-clearance transform, and
stages a private dressing ModelDoc with only its pool import and three coping
material bindings replaced. Existing collision boxes/hulls and ModelDoc physics
compare exactly. The total remains 39,524 triangles. All 27,164 non-coping faces,
including positions, normals, UVs and material names, compare exactly with the
active route-clearance pool import.

The native editor loaded the model and three materials successfully. Veridant
was saved with Dressing's renderer pointing to pool-coping-v3/dressing.vmdl.
The before/after images under output/veridant/pool-coping-v3 capture the actual
displayed editor viewport at world 155,-245,62, angles 10,130,0 and FOV 80.
Lighting, exposure and post-processing were preserved throughout comparison.
No runtime FPS improvement is claimed.
