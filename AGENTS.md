# Scope

Maintain this independent gamepad fixture project. Source STEP inputs live in
`design/source`; generated delivery packages belong in ignored `build/` and
GitHub Releases. Keep public README links pointed at Release downloads.

Current design (v3.5.1) uses a 10 mm aluminum base tapped M5x0.8 directly (no thread
inserts) and matte black anodized, a revised `column_lower` (option B, derived by script
into the source), and nine prints, all in black PLA Basic. The cradle is split into a frame
and a hub, and the upper jaw slider carries two friction-fit contact blocks, which print
together on one runner. `scripts/update_v35_sources.py` wrote the v3.5 cradle/slider
revision and `scripts/update_v351_plate_drill.py` the v3.5.1 plate into the source. Print
colors and presentation colors are separate in `config/colors.json`: prints, the anodized
plate and the URDF are black, and renders use presentation colors. Part display names are English with original IDs kept. The
panels beside the inner column are "gusset plates" (斜板), never "ears".
The owner-edited slider geometry is authoritative and may be changed only on owner instruction.
The build copies the English source STEP files; it does not derive the column or the v3.5
revision again, and it must build from tracked files alone.

Use millimetres for CAD. Read actual exported solids when checking dimensions.
Distinguish nominal geometry/static calculations from physical strength tests.
Controller reference CAD and textured renders retain BatonyRobson's CC BY4.0;
original fixture work is MIT by5o1. Preserve these notices in release bundles.

Use the approved upstream Blender/Cycles scene for controller appearance. Never
replace its PBR materials with a plain preview while calling it the approved
render. Inspect rendered images before publication.

Do not add parent-workspace paths, remote profiles, credentials or private logs.
