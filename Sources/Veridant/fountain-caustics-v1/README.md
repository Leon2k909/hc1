# Fountain caustics trial

Fountain-local variant of the existing circular water shader. Two counter-moving
caustic samples follow the staging engine LightModulators.hlsl animation recipe.
The engine caustics texture was exported from its built-in blue water material.
The pattern modulates the captured basin beneath the refracted surface. This is
a refraction approximation, with no separate light projector or WaterBody.

The original fountain_deep_water.vmat remains available. Only the Forecourt
fountain water renderer material override changes. The new material uses working
NormalA/NormalB texture inputs, reduced normal strength and absorption distance
20 instead of 14. Geometry, circular waterline and water level are retained.

Native viewport before/after captures and verification are saved under
output/veridant/fountain-caustics-v1. Camera position 340,-1200,105, angles
15,-143,0, FOV 80. Ripple and flow phases advance between captures.

Staging animation source
https://github.com/Facepunch/sbox-public/blob/3e083ab39fa5be063a94d9c1e08d37d7aa83a7ca/game/core/shaders/common/classes/LightModulators.hlsl
