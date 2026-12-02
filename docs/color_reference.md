# Print and presentation colors

`config/colors.json` schema version 2 gives every printed part a `print` entry and a separate `presentation` entry. HEX/RGB values are sRGB references, not measured filament reflectance. The printing list, filenames, swatch PDF and visual URDF use `print`. Rendering inputs and composed legends use `presentation`.

Every one of the nine prints uses **Black Bambu Lab PLA Basic 10101**, #000000. Delivery filenames end in `_PLA_Black_10101.stl` or `.step`; source filenames retain stable IDs. The color swatch PDF has nine entries, one per part. Confirm the supplier's actual swatch before printing.

| Part ID | Presentation color | HEX | PLA Basic reference number |
| --- | --- | --- | --- |
| column_lower | Black | #000000 | 10101 |
| column_sleeve | Blue | #0A2989 | 10601 |
| cradle_lower_jaw | Orange | #FF6A13 | 10300 |
| cradle_hub | White | #FFFFFF | 10100 |
| slider_upper_jaw | Red | #C12E1F | 10200 |
| slider_contact_block_L | Blue | #0A2989 | 10601 |
| slider_contact_block_R | Blue | #0A2989 | 10601 |
| hirth_fixed | Sunflower Yellow | #FEC600 | 10402 |
| hirth_moving | Sunflower Yellow | #FEC600 | 10402 |

Each newly composed image states: “Presentation colors; the reference build prints every part in black PLA Basic.” The retained base image shows position annotations and is historical. Blue marks four active mounts; orange marks four spare rear-shift positions. The controller keeps the approved PBR materials, UV maps and Boiler Room lighting.

The fixed visual URDF has 64 part links, one root and 64 fixed joints (72 before the v3.5.1 insert removal). Printed parts are black. The aluminum plate is black too: from v3.5.1 it is matte black anodized, recorded in `purchased_part_finishes` (nominal #000000, not a measured color). Other purchased parts are neutral gray (#b7bdc4), including silicone and hardware. Meshes and translations use meters; manufacturing STL files use millimeters. No articulated adjustments, collisions, inertia or contact model is supplied.

Presentation aluminum remains opaque #bfc5cb, roughness 0.32, metallic 0.8, in renders only; the production plate is matte black anodized. Numeric palette values govern; lighting and color management affect rendered pixels. Color numbers do not select spool versus refill packaging. Existing v3.4.0 downloads retain their historical palette and material descriptions.

The existing palette references are the [Bambu PLA Basic HEX table](https://store.bblcdn.com/s6/default/576cc0a390294c4a852b1e8a036dfe91/Bambu_PLA_Basic_Hex_Code.pdf) and [Bambu Studio color configuration](https://github.com/bambulab/BambuStudio/blob/master/resources/profiles/BBL/filament/filaments_color_codes.json). This revision adopts the owner's specified values; it does not independently recheck supplier stock.
