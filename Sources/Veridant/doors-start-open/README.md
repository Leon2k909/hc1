# Veridant open circulation defaults

14 of 15 active hinged entrances now start fully open at spawn and round reset.
Main reception, both cafe fronts, operations lobby/east/garden, lounge courtyard,
garden and side entrances, lounge/cafe west entrances, gallery terrace and the
lounge-cafe link use signed 90-degree startup angles. West entrances at world
y712 swing toward the interior. All selected pairs use existing `paired_door`
interaction. Source generator updated in `Tools/veridant_reception_doors.py`.

Upper gallery balcony remains closed initially because of its constrained landing.
Operations courtyard and stair-garden hinged pairs were already disabled behind
replacement entrances. Disabled courtyard startup properties restored to zero.
Automatic sliding entrance retains its existing operation.

Actual component startup produced 28 open active leaves. Player-sized 32 by 32
by 64-inch straight sweeps at three lateral offsets passed for 13 entrances at
z6 above local floor. Lounge courtyard sweeps hit its existing raised threshold
at z6/12, then passed at z18/24. Player StepHeight is 18. This entrance still needs
a live movement check over the threshold. No full-map sprint playtest claimed.

Three matching actual viewport before/after comparisons in
`output/veridant/doors-start-open/comparison.png`. After captures show component
startup invoked in the editor. Original authoring transforms and camera restored.
Scene saved with startup properties, paired tags and existing disabled states.
