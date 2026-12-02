# Reproducible rendering reference

The v3.5.1 build prepares fixture meshes, the active controller placement, English legends and separate print/presentation palettes in `build/v3.5.1/render_inputs/`. It packages those inputs as `render_inputs_v3.5.1.zip`. The build itself does not run Blender.

The approved upstream packed scene is external to this repository. Preserve it byte for byte: SHA-256 `1ff81e02d4d41dc22e59f14b181d2119851e913c3c955628f74f3d2a0aaa210b`. Use Blender 4.5.9/Cycles, CPU with 32 fixed threads, 64 samples and denoising. Retain Standard / None / Exposure 0 / Gamma 1 and the approved Boiler Room strength 1.0. Do not replace the 16 controller meshes' PBR materials, UV data or packed image maps.

For v3.5, copy the approved scene into the designated new rendering run directory and place the generated render inputs beside it. From that directory:

```sh
/path/to/blender --background approved.blend --threads 32 \
  --python-exit-code 1 --python render_scene.py \
  -- . 3 --palette colors.json --only overview mounted
python compose_renders.py 3 . --palette colors.json --only overview mounted
```

The renderer asserts the Blender version, scene hash, 16 controller meshes and visible geometry inside normalized camera bounds 0.03..0.97. Both views use the existing round-3 cameras and 2000 x2000 raw pixels, with automatic framing around the actual visible geometry. `round3/record.json` records camera/projection bounds and timing. The mounted controller uses the active `table_from_pad` from the manifest: the old rotation plus exactly 1.65 mm along pad +y, with the same 153 mm width-derived scale.

Printed fixture parts use the `presentation` palette: black column base, blue sleeve, orange frame, white hub, red slider, blue contact blocks and yellow Hirth discs. Purchased parts retain neutral presentation materials, including opaque aluminum in the mounted view. Every new composed image states: “Presentation colors; the reference build prints every part in black PLA Basic.” Printing lists, filenames, swatch PDFs and the visual URDF instead use the black `print` palette.

Only overview and mounted are rerendered. `docs/media/base.png` stays byte-identical because its only manufactured visible body is the unchanged aluminum plate. Its blue active and orange spare mounting discs remain annotations, not manufactured geometry. At v3.5.0 all eight positions used M5x0.8 1.5D tangless inserts; v3.5.1 taps them M5x0.8 directly. Drawings and STEP govern machining. v3.5.1 reduces the plate bores from 6.04 to the 4.2 M5 tap drill and removes the wire thread inserts; the opaque 10 mm annotation discs cover every bore, so `base.png` is unaffected, and overview/mounted are retained from the v3.5.0 render (G8 proves that only the plate mesh changed and the insert meshes were removed).

Composition uses DejaVu Sans. Inspect every composed PNG before copying it to `docs/media/`. The v3.5 settings, hashes, pose and visual inspection record live in `validation/v35-render-record.json`. Earlier render records remain history. Rendered appearance does not validate physical fit, spring forces, strength or printing.

Controller reference and imagery: BatonyRobson, CC BY 4.0. Boiler Room by Poly Haven: CC0. Original fixture work: MIT by 5o1. Preserve LICENSE and THIRD_PARTY_NOTICES.md in rendering inputs and delivery bundles.
