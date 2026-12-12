# Operations garden entrance starts open

Both existing leaves were already tagged `paired_door`. Added optional signed
`Door.InitialOpenAngle`, default zero for existing doors. This pair uses +90 and
-90 degrees, opening the full entrance at spawn and round reset. Scene properties
saved through native editor. Generator persists angles and pair tags.

Native component checks invoked the actual startup, paired use, fixed update and
round reset handlers in the edited scene, restoring editor transforms afterward.
Both leaves started open, paired close completed, and round reset returned both
to open. Three 32 by 32 by 64-inch player-box sweeps passed through the opening,
straight and at opposite angles, without collision or starting solid. C# compile
succeeded. These checks are component and physics validation, not a live sprint
playtest.

Matching native viewport comparison in `output/veridant/garden-door-open-v1`.
After image shows the start-open positions produced by actual component startup
invocation in the editor. Saved authoring transforms remain closed so spawn can
apply the configured opening angles once. Scene and original camera restored.
