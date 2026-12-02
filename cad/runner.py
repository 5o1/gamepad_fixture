"""Gunpla-style print runner for the two contact blocks (owner, 2026-12-02).

Owner: "我觉得更好的办法是像万代高达一样把零件打印（注塑）到同一块板上，安装的时候拆下来" (rendering: better to print the
parts onto one plate like a Bandai Gunpla runner and break them off at assembly) and "要不要再用一个外框和连接颈把两个块框起来"
(rendering: frame the two blocks with an outer frame and connecting gates). Each 0.4 cm3 block is otherwise flagged as too
small by the printing center.

The released bed-zeroed print solids are only translated. A 31 x 24 x 3 frame (3 mm bar, 2 mm gaps) holds them through
three 2 x 1 x 1 gates on the bed: frame-L, L-R, R-frame, at mid-length of the blocks' 14 x 3 end faces.
  R1  one valid solid, bed Z0, 31 x 24 x 3; the STL is one watertight body of the same volume.
  R2  each block region of the runner equals the released print solid exactly (XOR volume 0).
  R3  every gate lands on a 14 x 3 end face, i.e. a face whose assembly normal is along the channel (X). The end faces only
      set the blocks' channel position; the friction-fit side faces, the roof-contact face and the pad face never carry a
      gate. In the Xbox setting (both blocks pushed right) three of the four gated end faces touch something: the right
      block's outer end rests on the channel end wall and the inner ends touch each other, so those nubs must be sanded flat.
      R3 records each gated face's contacts (3 x 3 samples pushed 0.05 mm outward into the slider / the other block).
      Negative control: the same sampling finds slider material on the friction-fit side faces, which the end-face rule rejects.
  Measured 2026-12-02: the right block has no contact-free face in the Xbox setting, so "gates on free faces only" is
  impossible; end faces are the least critical choice.
"""
import json
from pathlib import Path
import numpy as np
import trimesh
from build123d import Align, Box, Location, Pos, import_step, export_stl
from column_lower_b import GateFailure
from part_names import label, export_named_step
from palette import RUNNERS
from source_identity import location

NAME = 'slider_contact_blocks_runner'
BLOCKS = RUNNERS[NAME]
BAR, GAP, GATE = 3.0, 2.0, (2.0, 1.0, 1.0)   # frame bar width, block gaps, gate X x Y x Z
A = (Align.MIN, Align.MIN, Align.MIN)


def require(ok, message):
    if not ok: raise GateFailure(message)


def slider_hits(face, slider):
    """Count 3 x 3 interior samples of a face that have slider material 0.05 mm outside it."""
    hits = 0
    for u in (.2, .5, .8):
        for v in (.2, .5, .8):
            p = face.position_at(u, v); hits += slider.is_inside(p + face.normal_at(p)*.05)
    return hits


def make(out):
    out = Path(out); m = json.loads((out/'manifest.json').read_text()); rows = {r['name']: r for r in m['parts']}
    blocks = {n: import_step(out/'print'/f'{n}.step').solids()[0] for n in BLOCKS}
    sizes = {n: np.array(tuple(b.bounding_box().size)) for n, b in blocks.items()}
    require(all(np.max(abs(s-[9.5, 14., 3.])) <= 1e-6 for s in sizes.values()), f'R1: block print size changed: {sizes}')
    require(all(abs(b.bounding_box().min.Z) <= 1e-6 for b in blocks.values()), 'R1: block print solid not bed-zeroed')
    W, H, T = 9.5, 14., 3.
    X, Y = 2*BAR+3*GAP+2*W, 2*BAR+2*GAP+H                 # 31 x 24
    origin = {BLOCKS[0]: (BAR+GAP, BAR+GAP), BLOCKS[1]: (BAR+GAP+W+GAP, BAR+GAP)}
    offset = {}
    for n, (x0, y0) in origin.items():
        mn = blocks[n].bounding_box().min; offset[n] = np.array([x0-mn.X-X/2, y0-mn.Y-Y/2, -mn.Z])
    placed = {n: b.moved(Location(tuple(offset[n]))) for n, b in blocks.items()}
    frame = Pos(-X/2, -Y/2, 0)*(Box(X, Y, T, align=A)-Pos(BAR, BAR, 0)*Box(X-2*BAR, Y-2*BAR, T, align=A))
    gy = BAR+GAP+H/2-GATE[1]/2-Y/2
    gates = [Pos(x-X/2, gy, 0)*Box(*GATE, align=A) for x in (BAR, BAR+GAP+W, BAR+GAP+W+GAP+W)]
    part = frame
    for s in list(placed.values())+gates: part = part+s
    # R1
    solids = part.solids(); bb = part.bounding_box()
    require(len(solids) == 1 and solids[0].is_valid, f'R1: runner is not one valid solid ({len(solids)})')
    require(np.max(abs(np.array([tuple(bb.min), tuple(bb.max)])-[[-X/2, -Y/2, 0], [X/2, Y/2, T]])) <= 1e-6, 'R1: runner bounds')
    runner = solids[0]; runner.label = label(NAME)
    folder = out/'print_runner'; folder.mkdir(exist_ok=True)
    export_named_step(runner, folder/f'{NAME}.step')
    export_stl(runner, folder/f'{NAME}.stl', tolerance=.001, angular_tolerance=.1)
    mesh = trimesh.load(folder/f'{NAME}.stl', force='mesh')
    require(mesh.is_watertight and len(mesh.split(only_watertight=False)) == 1 and abs(mesh.volume-runner.volume) <= 1e-3*runner.volume,
            f'R1: runner STL not one watertight body of the STEP volume ({mesh.volume}, {runner.volume})')
    back = import_step(folder/f'{NAME}.step').solids()
    require(len(back) == 1 and abs(back[0].volume-runner.volume) <= 1e-6, 'R1: runner STEP re-import differs')
    # R2
    xor = {}
    for n, (x0, y0) in origin.items():
        region = Pos(x0-X/2, y0-Y/2, 0)*Box(W, H, T, align=A); cut = runner & region
        xor[n] = sum(s.volume for s in (cut-placed[n]).solids())+sum(s.volume for s in (placed[n]-cut).solids())
        require(xor[n] <= 1e-6, f'R2: runner block region differs from the released print solid: {n}, XOR {xor[n]}')
    # R3: map each block face back to the assembly pose; gates may land only on end faces (assembly normal along X).
    slider = import_step(out/'edit_table_up/slider_upper_jaw.step').solids()[0]
    assembled = {n: import_step(out/'edit_table_up'/f'{n}.step').solids()[0] for n in BLOCKS}
    attached, survey = [], {}
    for n in BLOCKS:
        other = assembled[BLOCKS[1] if n == BLOCKS[0] else BLOCKS[0]]
        back_to_assembly = location(np.linalg.inv(np.array(rows[n]['print_transform'])))
        survey[n] = []
        for i, f in enumerate(placed[n].faces()):
            a = f.moved(Location(tuple(-offset[n]))).moved(back_to_assembly); nrm = a.normal_at(a.center())
            survey[n].append(dict(face_index=i, area_mm2=a.area, assembly_normal=[round(nrm.X, 6), round(nrm.Y, 6), round(nrm.Z, 6)],
                                  end_face=abs(abs(nrm.X)-1) <= 1e-6, slider_hits_of_9=slider_hits(a, slider), other_block_hits_of_9=slider_hits(a, other)))
            if any(f.distance_to(g) <= 1e-6 and abs(abs(f.normal_at(f.center()).X)-1) <= 1e-9 for g in gates):
                attached.append(dict(block=n, **survey[n][-1]))
    require(len(attached) == 4, f'R3: expected four gate-face contacts, found {len(attached)}')
    require(all(a['end_face'] and abs(a['area_mm2']-42.) <= 1e-6 for a in attached), f'R3: a gate is not on a 14 x 3 end face: {attached}')
    rejected = [f for v in survey.values() for f in v if not f['end_face']]
    require(len(rejected) == 8 and all(f['slider_hits_of_9'] == 9 for f in rejected if abs(f['area_mm2']-28.5) <= 1e-6),
            'R3 negative control: the friction-fit side faces must be detected against the slider and rejected')
    sand = [a for a in attached if a['slider_hits_of_9'] or a['other_block_hits_of_9']]
    result = dict(pass_=True, runner=NAME, blocks=list(BLOCKS), frame_mm=[X, Y, T], bar_mm=BAR, gap_mm=GAP, gate_mm=list(GATE),
                  volume_mm3=runner.volume, STL_volume_mm3=float(mesh.volume), R2_xor_mm3=xor, R3_gate_faces=attached,
                  R3_face_survey=survey, R3_negative_control='friction-fit side faces detected 9/9 against the slider and rejected',
                  R3_gated_faces_in_contact=len(sand), physical_test_executed=False,
                  note='Break the blocks off at assembly, trim the gate nubs and sand both end faces of each block flat: in the Xbox setting the right block outer end rests on the channel end wall and the inner ends touch each other.')
    (out/'validation').mkdir(exist_ok=True)
    (out/'validation/print_runner.json').write_text(json.dumps(result, indent=2)+'\n')
    print('R1-R3 print runner gates PASS; negative control:', result['R3_negative_control'], flush=True)
    return folder
