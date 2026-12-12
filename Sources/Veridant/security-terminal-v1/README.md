# Operations security terminal

Security dashboard variant of the existing reception terminal. Removes the
reception logo and greeting from this instance, replacing them with a site
security overview for Courtyard, Garden, Operations and Promenade. Screen is a
static decorative access-monitor dashboard. Geometry and collision retain the
original terminal dimensions. Original reception model retained and still used
at the main reception.

`build.py` draws a new 1024-pixel dashboard and calls the shared terminal builder
with an alternate screen material and output path. Staged assets are registered
through the native editor. Operations object uses the new model at
`(-549,-20,42)`, yaw 180. Generator updated in `Tools/veridant_waiting_area.py`.

Native scene saved. Matching actual editor viewport comparison in
`output/veridant/security-terminal-v1/comparison.png`.
