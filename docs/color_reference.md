# One fixture palette

`config/colors.json` defines the PLA Basic material, official Bambu color names/numbers, and assignments for the six printed parts. The printing color CSV/PDF, visual URDF and rendering scripts consume the same palette. HEX/RGB values are sRGB display references; confirm actual PLA Basic supplier swatches before production. No printed part is green; only the two Hirth discs share a color.

The current English delivery uses `01_printed/print_colors.csv` and `.pdf`. Production STL files are in mm. Delivery STL/STEP filenames contain the stable part ID, material, color and Bambu color number, for example `column_lower_PLA_Black_10101.stl`. Source filenames and CAD bytes retain their original IDs. The column sleeve is described as having **clevis lugs**; panels beside the inner column are **gusset plates**.

`05_simulation_and_rendering/URDF/fixture.urdf` and `meshes/` form a fixed visual assembly with 60 part links, one root and 60 fixed joints. Meshes and translations are in meters; do not print these meshes. RGBA uses normalized sRGB from the palette. No collision geometry, inertias, masses or articulated adjustment behavior is supplied.

Purchased parts are gray in the overview and URDF. The mounted and base presentation views use the opaque aluminum material in `presentation_materials.aluminum`: color #bfc5cb, roughness0.32, metallic0.8, opacity1. This is a presentation default, not a production alloy, temper or finish specification. The approved controller PBR materials, UV maps and Boiler Room illumination remain authoritative. Lighting and color management can change visible colors; palette numbers govern.

The approved aluminum assembly PNGs retain the palette used before the PLA order. They are structural references, not current printing color swatches. New builds synchronize the print order, URDF and render-input palette; this material/color update did not run Blender or physically test PLA. Preserve historical rendering/strength records as history.

Color values come from the [official PLA Basic HEX table](https://store.bblcdn.com/s6/default/576cc0a390294c4a852b1e8a036dfe91/Bambu_PLA_Basic_Hex_Code.pdf); color names and numbers are cross-checked against [Bambu Studio's official color configuration](https://github.com/bambulab/BambuStudio/blob/master/resources/profiles/BBL/filament/filaments_color_codes.json). The order uses Black 10101, Blue 10601, Orange 10300, Red 10200 and Sunflower Yellow 10402. Color numbers do not select spool versus refill packaging.
