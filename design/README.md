# Editable design sources

The active source revision is v3.5; the package name is `gamepad_fixture_v3.5.1`. `source/edit_table_up/` holds the authoritative assembly STEP bodies in millimeters. `source/print/` holds bed-zeroed manufacturing STEP/STL files. Stable part IDs and English display names are preserved. The owner-approved R10/10a cradle and R9 slider geometry is final.

At v3.5.0 the assembly contained 72 solids: nine printed parts and 63 purchased bodies. The frame, hub, slider and two contact blocks use the reviewed packages. Four 2 mm silicone pieces replace the earlier jaw/back-pad layout. There is no back pad. Guide axes move from x=+/-10 to +/-8.25. The slider group and controller move exactly 1.650000000000 mm along pad +y; rods and cradle remain fixed. Springs keep their wire, OD, 7.5 coils and open end form with pitch adjusted for a 28.35 mm rest length.

`source/manifest.json` uses the active `table_from_pad` matrix. The unchanged rotation is 45 degrees about table X; the translation is (0, -52.271051094892435, 221.8275915382272) mm. `historical_v3_4_table_from_pad` and the original `v3_2_table_from_pad` preserve the old transform. Historical source and validation records remain unchanged. Consumers must use the active matrix.

On the designated CAD host, reproduce this source revision from Git baseline `4f81cb0a8d4439d46807ff2ef284569016047eed` and the ignored input directories:

```sh
python scripts/update_v35_sources.py --cradle build/v35/cradle --slider build/v35/slider
python scripts/build.py
python scripts/validate.py --out build/v3.5.1
python -m unittest discover -s tests
```

The revision script runs G1 package fidelity once and records its measured results and source hashes. Regular builds verify those tracked hashes and recompute G2-G5/G7 without ignored input folders. The revision script does not change Git state. It records input SHA-256 values, placements, spring parameters and reviewer evidence in `source/revision_v35.json`. `PROVENANCE.json` adds the new record and retains the complete prior provenance. Regular builds copy the source STEP files; they do not derive the column or regenerate reviewed geometry.

Print orientations are rigid transforms verified against actual exported solids. Frame: lower-jaw bottom down and guides vertical. Hub: minus-X face down and pivot bore vertical. Slider: flat top down and channel upward. Blocks: 9.5 x14 roof-contact face down, 3 mm high. The column base, sleeve and Hirth discs retain both STEP and STL bytes from v3.4. Every printed part is Black PLA Basic 10101; presentation colors are separate.

The aluminum base remains 240 x130 x10, Z0.75..10.75. v3.5.1 (`source/revision_v351.json`, written once by `scripts/update_v351_plate_drill.py` from the v3.5.0 sources) taps its eight holes M5x0.8 directly: bores at the 4.2 mm tap drill instead of the 6.04 mm installed insert envelope, and no wire thread inserts. The plate finish is matte black anodize, with the threads masked or chased afterward. The assembly has 64 solids: nine printed parts and 55 purchased bodies. Column option B, base bolts, washer stacks and base manufacturing geometry remain unchanged. Historical derivation scripts and records describe their original revisions and do not replace the active source.

Controller reference CAD and textured imagery retain BatonyRobson's CC BY 4.0; original fixture work is MIT by 5o1. These snapshots do not claim original parametric feature history. No v3.5 physical printing, fit, strength, glue, creep, torque or drop test has been performed.
