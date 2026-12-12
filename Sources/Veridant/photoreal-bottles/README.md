# Detailed back-bar bottles

The 2026-11-11 replacement uses four CC0 Poly Haven Wine Bottles 01 variants
by Rico Cilliers and Jurita Burger. See ATTRIBUTION.md for licence and source.
The prior procedural recipe is retained as previous-procedural.py.

prepare.py imports the source glTF into background Blender 5.3, reduces geometry
while retaining UV/material boundaries, and writes game-meshes.json plus an
editable game-bottles.blend. Bordeaux, Alsace, Burgundy and Champagne exports
contain 1,825 / 2,161 / 1,794 / 2,296 triangles. Exported positions, UVs and
normals pass finite-data checks and normals remain unit length.

Tools/veridant_backbar_bottles.py places the four bottle types into the existing
85 stock positions, retaining the cabinet generator's random sequence. Original
paper, glass and seal textures supply normal/roughness/metal/alpha data. The
follow-up local-render pass uses refractive glass over absorbing wine cores,
with source-strength paper normals. Earlier opaque dielectric materials are
retained in the bar-glass-render-v4 prior-file snapshots.

OBJ material names are direct materials/veridant/photoreal-bottles resource
paths. Shared ModelDoc rebuilds therefore retain the bottle bindings even when
their parent material-remap list predates this pass.

The active route-clearance model's three existing shelf mesh variants receive
the same portal warp used by Sources/Veridant/route-clearance-snd-v1/build.py.
Cabinet, shelf, backing, LED and serving-steel geometry/UV comparisons match
their pre-import counterparts. Current displays contain 76,986 / 38,305 /
92,726 triangles, 208,017 combined. The active model compiles and loads without
an error model. Runtime performance has not been benchmarked.

Native displayed viewport captures, prior files and integration checks are
under output/veridant/photoreal-bottles. Scene-object and camera changes made by
the concurrent route-clearance work are retained in its active model.
