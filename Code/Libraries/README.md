# HC1 local libraries

The current `hc1.sbproj` opens as RazedTest. Its generated solution is
`razedtest.slnx`. The game project compiles the C# files in this folder directly.
Use these copies for game fixes and include them in a fresh checkout.

The older `hc1.slnx` and `razed.slnx` reference separate projects under the
top-level `Libraries` directory. They don't describe the current compiler setup.
Editing those package sources alone won't change the current build.

When updating the four Facepunch libraries, compare both trees first. The local
`facepunch.libevents/GameEvent.cs` resets its handler cache on hotload and checks
base types for explicit interface handlers. Keep those behaviours when merging
upstream changes. If the editor starts generating direct library references again,
verify that only one copy of each type is compiled.
