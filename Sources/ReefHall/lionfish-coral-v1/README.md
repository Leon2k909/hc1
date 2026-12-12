# Coral lionfish

An alternate red lionfish for Reef Hall. Its asset name is `lionfish_coral`. The original `lionfish`, species registry and tank assignments are unchanged.

## Files
- `Lionfish_Coral.blend` contains the editable mesh and packed colour texture. Open in Blender 5.3. The images in this folder are native Blender viewport captures with the same views for both fish.
- `Assets/models/maps/reefhall/fauna` contains the OBJ, MTL, colour atlas, ModelDoc and material sources. These are staged for review and reference the existing HC1 fish shader. They haven't been compiled or tested in s&box.
- `measurements.json` records dimensions, swimming parameters and part counts. The shader and generator use inches, with +X facing forward and +Z up. OBJ axes follow the existing project convention.
- `mesh_check.json` records the Blender geometry checks. UVs intentionally share the painted texture between mirrored sides, matching rays and paired surfaces. The model origin sits within the swimming body, so some fins extend below zero.

## Reproduction
The generator runs against the canonical checkout specified in `shoal.py`. It only writes the alternate model in this folder. The Python environment needs NumPy, SciPy and Pillow. Run `lionfish.py` to build the geometry and ModelDoc files and `pigment.py` to create the colour atlas. The mesh generator calls Reef Hall’s shader parameter and reach functions. It checks the U coordinates for the animated fins, manifold edge counts and the triangle areas. `viewport.py` is for a fresh Blender process with the factory startup scene and the argument `-- compare`. It takes screenshots in the open editor, saves the separate Blender source and exits. Do not run it inside a working scene.
