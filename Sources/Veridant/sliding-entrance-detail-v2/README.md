# Operations sliding entrance detail trial

The pool's previous finish and generation recipe were restored after the user
preferred them. Granite v3 source maps, materials and model remain retained.

This separate trial replaces the sliding entrance's five render-model bindings.
Each leaf now has bevelled bronze extrusions, inset glazing beads, EPDM seals,
two glass surfaces and lower face plates. The fixed assembly has formed track
housing with an open underside, two rails, a sensor window, fasteners, jamb
returns, base shoes and a flush threshold. Existing project metal textures are
reused with grain mapped along each extrusion.

build.py stages two render-only models and three materials. Leaves contain
796 triangles each, track/jamb assembly 1,628, 4,812 total. Old source models
remain available. Leaf local bounds are X ±0.77, Y ±15, Z 0–96. The existing
panel transforms, colliders, controller and references remain retained.

Native checks compare all four serialized colliders and closed transforms to
scene-before.json, then exercise the existing controller at five fractions.
Panel height and scale remain correct throughout travel. Loaded models have no
error flag. Full runtime player traversal has not been tested for this trial.

Matched displayed editor captures are under
output/veridant/sliding-entrance-detail-v2. Camera is -155,-260,62, angles
4,-160,0, FOV 80. The scene was saved through the native editor.

## Anthracite finish revision

Active extrusions now use generated matte anthracite powder-coat albedo with
uniform physical UV scale (12 units per tile in both directions). Sensor and
mesh geometry retained. Bronze material and previous builder retained in
Sources/Veridant/door-powdercoat-v3. Live viewport captures and five-position
controller/collider checks saved under output/veridant/door-powdercoat-v3.
