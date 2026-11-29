# Validation scope

The v3.5.0 build validates nominal exported CAD, source fidelity, print registration, documents and package consistency. It does not certify physical strength. None of the v3.5 parts has been printed or physically tested; fit, glue strength, creep, drops, dimensional repeatability, torque and robot/world calibration remain unverified.

`build/v3.5.0/validation/v35_gates.json` records G1–G5 and G7. `gates.json` retains the still-valid base-plate gates. `G6_pipeline.json` and `final_review.json` cover the exported delivery. The build expects 72 valid assembly solids, nine prints, 63 purchased bodies and 51 byte-identical retained source bodies against v3.4 HEAD `4f81cb0`. Controller surfaces are references and are excluded from solid counts.

The one-time source revision runs G1: it reads each changed export and compares it to the delivered package after its prescribed rigid placement: one valid solid, relative volume tolerance 1e-6, bounds tolerance 1e-6 mm, identical face count, and bidirectional surface samples within 1e-5 mm. Sampling includes at least five points per edge and samples on every face. D4 spring pitch changes are explicit exceptions to rigid package fidelity and are checked separately. The revision stores G1 values and the spring package-move proofs in `revision_v35.json`. Regular builds report G1 as recorded at source revision, verify every recorded source SHA-256, and recompute G2-G5/G7 from tracked source files and Git baseline objects. No ignored package directory is read by builds, validation or tests.

G2 proves unchanged assembly STEP bytes, four unchanged print STEP/STL pairs and the unchanged guide coupon. G3 proves the exact 1.65 mm pad-y controller translation, unchanged rotation, and controller STEP/STL vertex agreement within 1e-6 mm. The controller STL is ASCII to retain the required coordinate precision without retessellation.

G4 checks all 2,556 pairs for penetration above 1e-3 mm3. Disjoint bounding boxes and positive exact minimum distances establish clearance; near pairs use non-destructive exact common solids. Only four declared nominal screw–nut thread annuli are allowed: upper stop, lower stop and left/right frame-hub joints, sourced to the cradle R10 report and packing JSON. Nominal zero-volume contacts are listed separately. Every slider-group body also receives exact external minimum-distance checks. G5 registers all nine print bodies to assembly geometry with rigid transforms and checks the specified bed planes at Z0.

G7 uses measured spring seats at pad y=32 and 62 in the package. At the new rest pose the lower seat is 33.65, giving 28.35 mm installed length. At package upper travel s=7.5 the length is 22.50 mm, with 9.50 mm remaining above the manifest's specified maximum solid height of 13.00 mm. The ideal 7.5 x1.1=8.25 mm coil stack is not substituted for that conservative purchase specification. Actual spring force and end seating are untested.

Reviewer evidence preserved in `design/source/revision_v35.json` includes S6 ratios 0.7211 / 0.4001 / 0.6157, R9's 504 mm3 roof addition, the -8.26 mm seat stop with 0.300 mm rail gap, the M3x10 fully seated 1.030 mm clearance, M3x12 interference, the 29-solid combined upper review, tilt range -134..98 degrees and C9 internal-slit results. Long travel/tilt/slit reviews are attributed package evidence, rather than claimed as newly executed sweeps.

The base-plate gates still check option B's analytic volume and upper sections, four counterbores, base insert and washer stacks, flange contact, absence of base-joint penetration, registered print geometry and a 9 mm plate negative control that must fail seating. The source column is copied, not derived again. STI machining instructions and supplier tolerances remain as before.

The new negative control supplies the real v3.4 manifest to the v3.5 reviewer and records its rejection in `validation/negative_v34_manifest.json`. Tests retain the base checks and replace the obsolete 34-source/old-slider identity assertions with 51 retained v3.4 bodies and nine revised print registrations. The English scanner decodes STEP Unicode escapes, scans filenames/text and extracts PDF text.

Package printability surveys and mesh-only controller clearances are informational. They are not slicing, exhaustive wall, real controller contact or physical strength certificates. The guide coupon retains its original geometry; its diameter and seat compatibility are reported separately. Steel bolt screening remains a nominal static calculation with assumed loads and preload, not insert pullout, PLA creep, clamp or overall-joint qualification.

```sh
python scripts/build.py
python scripts/validate.py --out build/v3.5.0
python -m unittest discover -s tests
```

G9 runs the build, validator and full unit-test suite in a fresh file-list copy with Git objects and no initial `build/` directory. A separate fresh copy with the packages verifies source reproduction.

G8 uses the unchanged approved Blender 4.5.9 scene, verifies 16 controller meshes and camera framing, and applies the active source pose. See `docs/validation/v35-render-record.json` for render evidence. Earlier files in that directory remain historical records.
