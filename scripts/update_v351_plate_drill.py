"""Owner-requested v3.5.1 source fix: an M5-tapped plate without wire thread inserts.

Owner, 2026-12-02:
  "发现一个错误：需要攻丝的孔，目前的图纸中的直径不是为了攻丝而打的孔的直径。这样会造成加工错误" → "修复这个问题"
  (rendering: the holes to be tapped were not drawn at the tap-drill diameter, which would cause a machining error; fix it)
  "我提交报价单的时候客服跟我说，铝板攻丝后就不用螺套了" → "动手"
  (rendering: the supplier said that once the plate is tapped no thread inserts are needed; go ahead)
  "我最后选择对铝板做黑色氧化哑光的表面处理" → "go"
  (rendering: in the end I chose a matte black anodized finish for the aluminum plate; go)

v3.5.0 modeled the eight plate bores at 6.04 mm, the installed STI insert envelope. That is not a machinable bore.
This script rewrites the plate from the v3.5.0 sources (Git b19b3e9):
  - base_aluminum: eight bores at the 4.2 mm M5x0.8 tap drill, tapped through; the thread is not modeled;
  - hardware_base_insert_0..7: removed (no inserts); BOM line B04 goes with them;
  - manifest.json: board hole_d 6.04 -> 4.2, board thread spec replaces the insert, board finish (matte black anodize),
    release v3.5.1, eight rows removed.
The unchanged M5x20 bolts now overlap the tap-drill bore by the nominal thread engagement (r 2.1..2.5, Z1.75..10.75);
that overlap is declared and checked analytically. Run once with build123d on the designated CAD host. No Git state is changed.
"""
import argparse, copy, hashlib, json, math, re, sys
from pathlib import Path
import numpy as np
from build123d import import_step
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cad'))
from geometry import bounds
from source_identity import git_bytes, read_bytes
from part_names import label, export_named_step
from base_plate import THREAD, FINISH, BOLT_THREAD_OVERLAP_MM3, make_plate
from base_review import cylinders

BASELINE='b19b3e961e53da15c737bf873a4be3f02406dd6b'   # released v3.5.0
STAMP='2026-12-02T00:00:00'
PLATE='base_aluminum'; INSERTS=[f'hardware_base_insert_{i}' for i in range(8)]; BOLTS=[f'hardware_base_M5_{i}' for i in range(4)]
OLD_D, NEW_D = 6.04, THREAD['tap_drill_mm']
OWNER=[dict(date='2026-12-02', words='发现一个错误：需要攻丝的孔，目前的图纸中的直径不是为了攻丝而打的孔的直径。这样会造成加工错误',
            rendering='Error found: the holes that need tapping are not drawn at the tap-drill diameter, which will cause machining errors.'),
       dict(date='2026-12-02', words='修复这个问题', rendering='Fix this problem.'),
       dict(date='2026-12-02', words='我提交报价单的时候客服跟我说，铝板攻丝后就不用螺套了',
            rendering='When I submitted the quote, customer service told me that once the aluminum plate is tapped, the thread inserts are not needed.'),
       dict(date='2026-12-02', words='动手', rendering='Go ahead (tap the plate M5 directly and remove the inserts).'),
       dict(date='2026-12-02', words='我最后选择对铝板做黑色氧化哑光的表面处理', rendering='In the end I chose a matte black anodized finish for the aluminum plate.'),
       dict(date='2026-12-02', words='go', rendering='Go (finish on the drawings, BOM and instructions; black plate in the visual URDF).')]


def sha(b): return hashlib.sha256(b).hexdigest()


def export_source_step(body, path):
    """Fix only the volatile FILE_NAME timestamp; retain all geometry bytes."""
    export_named_step(body, path)
    data, count = re.subn(rb"(FILE_NAME\(\s*'(?:''|[^'])*',\s*')\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", rb"\g<1>"+STAMP.encode(), path.read_bytes(), count=1)
    assert count == 1, 'Expected one STEP FILE_NAME timestamp'
    path.write_bytes(data)


def vol(s):
    return sum(x.volume for x in s.solids()) if s is not None else 0.


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--recorded-render-inputs', type=Path, required=True,
                   help='directory with payload.json and meshes.npz from the released render_inputs_v3.5.0.zip')
    a = p.parse_args()
    src = ROOT/'design/source'; rev35 = json.loads((src/'revision_v35.json').read_text())
    record = json.loads((ROOT/'docs/validation/v35-render-record.json').read_text())
    step = lambda n: f'design/source/edit_table_up/{n}.step'
    rels = [step(n) for n in [PLATE]+INSERTS]+['design/source/manifest.json']
    before = {r: git_bytes(ROOT, BASELINE, r) for r in rels}
    for r, b in before.items():
        assert sha(b) == rev35['source_files'][r], f'v3.5.0 source does not chain to revision_v35: {r}'
        assert (ROOT/r).read_bytes() == b, f'working tree differs from v3.5.0 before the fix: {r}'
    m = json.loads(before['design/source/manifest.json']); m350 = copy.deepcopy(m)
    holes = [tuple(h) for h in m['board']['holes']]
    assert m['board']['hole_d'] == OLD_D and len(holes) == 8 and len(m['parts']) == 72
    # Plate: only material is added, exactly the eight annuli between the 4.2 tap drill and 6.04.
    old = read_bytes(before[step(PLATE)]).solids()[0]
    new = make_plate(); new.label = label(PLATE)
    removed, added = vol(old-new), vol(new-old)
    analytic = 8*math.pi*((OLD_D/2)**2-(NEW_D/2)**2)*10
    cyl = cylinders(new)
    assert removed <= 1e-6 and abs(added-analytic) <= 1e-3, (removed, added, analytic)
    assert np.max(abs(np.array(bounds(old))-np.array(bounds(new)))) <= 1e-9
    assert len(cyl) == 8 and all(abs(c['radius_mm']-NEW_D/2) <= 1e-9 for c in cyl)
    assert sorted((round(c['axis_origin_mm'][0], 6), round(c['axis_origin_mm'][1], 6)) for c in cyl) == sorted(holes)
    proofs = {PLATE: dict(old_volume_mm3=old.volume, new_volume_mm3=new.volume, removed_mm3=removed, added_mm3=added,
                          analytic_added_mm3=analytic, bounds_mm=bounds(new), bore_diameter_mm=NEW_D, bores=len(cyl))}
    # Unchanged bolts: each now overlaps the plate by exactly the nominal thread engagement annulus.
    engagement = []
    for n in BOLTS:
        bolt = import_step(src/'edit_table_up'/f'{n}.step').solids()[0]
        bb = np.array(bounds(bolt)); xy = bb[:, :2].mean(0)
        assert any(np.max(abs(xy-h)) <= 1e-9 for h in holes), n
        common = new & bolt; v = vol(common); cb = np.array(bounds(common))
        assert abs(v-BOLT_THREAD_OVERLAP_MM3) <= 1e-3, (n, v, BOLT_THREAD_OVERLAP_MM3)
        assert np.max(abs(cb[:, 2]-[1.75, 10.75])) <= 1e-6 and np.max(abs(cb[:, :2]-[xy-2.5, xy+2.5])) <= 1e-6, (n, cb)
        engagement.append(dict(bolt=n, xy_mm=xy.tolist(), overlap_mm3=v, analytic_mm3=BOLT_THREAD_OVERLAP_MM3, z_mm=[1.75, 10.75]))
    proofs['bolt_thread_engagement'] = engagement
    export_source_step(new, src/'edit_table_up'/f'{PLATE}.step')
    back = import_step(src/'edit_table_up'/f'{PLATE}.step').solids()[0]
    assert abs(back.volume-new.volume) <= 1e-6 and np.max(abs(np.array(bounds(back))-np.array(bounds(new)))) <= 1e-9
    for n in INSERTS: (src/'edit_table_up'/f'{n}.step').unlink()
    m['parts'] = [r for r in m['parts'] if r['name'] not in INSERTS]
    row = next(r for r in m['parts'] if r['name'] == PLATE)
    row.update(solid_volume_mm3=back.volume, bounds_mm=bounds(back), valid_solid=back.is_valid)
    m['historical_v3_5_0'] = dict(note='Wire thread inserts in 6.04 mm modeled bores; replaced in v3.5.1 by a directly tapped M5 plate',
                                 board_hole_d=OLD_D, board_insert=m['board'].pop('insert'),
                                 hardware_base_wire_insert=m['parameters']['hardware'].pop('base_wire_insert'),
                                 insert_parts=[r for r in m350['parts'] if r['name'] in INSERTS])
    m['board']['hole_d'] = NEW_D; m['board']['thread'] = THREAD; m['board']['finish'] = FINISH
    m['parameters']['hardware']['base_tapped_thread'] = THREAD
    m['release'] = 'v3.5.1'
    m['revision_note'] += '; v3.5.1: plate tapped M5x0.8 through at the 4.2 drill, no wire thread inserts, matte black anodize (revision_v351.json)'
    (src/'manifest.json').write_text(json.dumps(m, indent=2)+'\n')
    # Recorded v3.5.0 render inputs, so G8 can prove what changed since the README images were rendered.
    payload_bytes = (a.recorded_render_inputs/'payload.json').read_bytes(); npz = (a.recorded_render_inputs/'meshes.npz').read_bytes()
    assert sha(payload_bytes) == record['input_hashes']['payload.json'] and sha(npz) == record['input_hashes']['meshes.npz'], 'not the recorded v3.5.0 render inputs'
    arrays = np.load(a.recorded_render_inputs/'meshes.npz')
    per_part = {n: sha(arrays[n+'_v'].tobytes()+arrays[n+'_f'].tobytes()) for n in sorted({k[:-2] for k in arrays.files})}
    files = {r: dict(before_sha256=sha(before[r]), after_sha256=sha((ROOT/r).read_bytes()) if (ROOT/r).exists() else None) for r in rels}
    revision = dict(source_revision='v3.5', release='v3.5.1', baseline_git_commit=BASELINE, owner_request=OWNER,
        change=dict(plate_bore_d_mm=[OLD_D, NEW_D], thread=THREAD, finish=FINISH, inserts='removed (8 bodies, BOM B04)',
                    unchanged='plate outline, thickness and hole positions; M5x20 bolts, washers, column and all other bodies',
                    declared_overlap=f'each M5 bolt overlaps the plate by the r2.1..2.5 x 9.0 thread engagement annulus, {BOLT_THREAD_OVERLAP_MM3:.6f} mm3'),
        changed_parts=[PLATE], removed_parts=INSERTS, changed_files=files, proofs=proofs,
        recorded_render=dict(record='docs/validation/v35-render-record.json', meshes_npz_sha256=sha(npz), per_part_sha256=per_part,
                             payload_v3_5_0=json.loads(payload_bytes),
                             decision='README images retained from the v3.5.0 render; only the plate bores (6.04 -> 4.2) and the removed inserts differ, not visible at image scale'),
        export_header_policy=dict(FILE_NAME_timestamp=STAMP, meaning='Fixed source-revision date for deterministic exports', geometry_bytes_modified=False))
    (src/'revision_v351.json').write_text(json.dumps(revision, indent=2, ensure_ascii=False)+'\n')
    provenance = json.loads(git_bytes(ROOT, BASELINE, 'design/PROVENANCE.json'))
    sources = {r: h for r, h in rev35['source_files'].items() if r not in files or files[r]['after_sha256']}
    sources.update({r: h['after_sha256'] for r, h in files.items() if h['after_sha256']})
    sources['design/source/revision_v351.json'] = sha((src/'revision_v351.json').read_bytes())
    (ROOT/'design/PROVENANCE.json').write_text(json.dumps(dict(revision='v3.5.1', baseline_git_commit=BASELINE,
        revision_record='design/source/revision_v351.json', source_files=sources, previous=provenance), indent=2)+'\n')
    print(json.dumps(dict(changed_files=files, plate=proofs[PLATE], engagement=engagement), indent=1))


if __name__ == '__main__': main()
