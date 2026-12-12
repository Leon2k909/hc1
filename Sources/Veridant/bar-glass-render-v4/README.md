# Local back-bar rendering and glass

Three display renderers now use their own recentered meshes at the actual
cabinet locations. The Buildings renderer uses buildings.vmdl with the three
duplicated shelf imports removed. Its ModelCollider continues to use the
existing route-clearance model. Scene was saved through the native editor.

Glass shells are refractive again. Opaque absorbing wine cores supply stable
volume behind the transparent shell and doorway glass. Paper normals use the
source glTF's 0.4 strength. Both earlier styling passes remain recoverable from
the retained source, asset and material snapshots in the output folders.

build.py reads state-before.json and the existing three authored display mesh
imports, recentres positions, and emits standalone models. RenderMeshFile names
use underscores. Full material resource paths resolve directly. The former
map-sized render origin is replaced by three local origins, giving reflection
selection and transparent sorting meaningful display positions and bounds.

Native model loads report valid display bounds, 90 inches high and 78 / 38 /
112 inches wide. World-space vertex round-trip errors are below 1e-5 inches.
Faces, UVs and normals compare exactly with the corresponding source imports.
The Buildings physics suffix compares exactly. No display colliders were added.

Evidence and prior assets are under output/veridant/bar-glass-render-v4.
before.png, after.png and full.png are captures of the displayed editor viewport
at the original shelf camera. The user entered play after scene saving, which
was left active. No runtime performance benchmark was performed.
