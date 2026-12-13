# HC1 (Razed) — Claude notes

This file is kept short on purpose. The full notes that used to live here (~900 KB) are split by section under `docs/notes/`. Open only the section you need.

## Key rules
- Active checkout on the user's PC: `D:\Documents\s&box projects\hc1\forked-shooter-main`. Use the s&box MCP (`sbox-cli --connect`) for editor work; don't take full control of the user's PC.
- Open and restart editors only with the Lemivax launcher and `-MinFreeGB 18` (it reuses an open hc1 editor and waits for RAM): two editors froze the user's 32 GB PC twice on 2026-11-12. Keep only the working scene tab open. See `AGENTS.md` Editor control.
- M4: `Assets/Weapons/M4A1/weapon_m4a1.prefab` ManualOffset.AimOffset must stay `0,0,0`.
- Shared camera look: ACES tonemapping, AO (radius 48, intensity 0.45, falloff 0.9, thin compensation 1), additive bloom (strength 0.1, threshold 1.6), vignette 0.08, PhotographicResponse 0.65. See the camera-look section.
- No CoD names, logos or markings anywhere.
- No lambdas inside explicit `IGameEventHandler<T>` methods.
- Editor tools can't use a type that is new to game code in the same hotload.
- Graphics upgrade work: one change at a time on a branch, shown to the user and approved before it is kept.
- Model upgrade priority: choose props visible at player eye level on main routes or frequently used interaction points. Avoid spending upgrades on hidden rooftop/background details unless requested (user preference, 2026-11-04).
- Model upgrades: check existing approved models and pending review candidates before building a replacement and reuse suitable ones. Prioritize substantial rebuilds of crude assets; small detail passes were insufficient. Orion uses the existing dark Collider chair, not a pale duplicate (2026-11-04).
- Prioritize model upgrades players can see up close during normal play; avoid inaccessible roofs and similar details (user request, 2026-11-04).
- Always show both before and after images for model and graphics improvements, with matching camera, framing and lighting. Include both images directly in the review response.
- Visual reviews and upgrade recommendations must use actual game/editor viewport captures. No temporary cameras, isolated scenes or offscreen renders unless explicitly requested and labelled; see `AGENTS.md` (user correction, 2026-11-05).
- Terrain relief is selective: the user does not want rises on every map or repeated patches just for coverage. Add only where the local ground and surroundings justify it; leave suitable flat areas alone (user preference, 2026-11-05).
- Keep this file small. Add new long notes as a new file in `docs/notes/` and a line at the end of `docs/notes/INDEX.md`, never here.

## Notes index

`docs/notes/INDEX.md` lists all 406 notes, oldest first. Grep it for the system, map or asset you are changing and open only the matching notes; its paths are relative to the repository root.
