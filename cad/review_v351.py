"""v3.5.1 tapped-plate gates (H1-H3): read exported geometry, never source constants alone.

H1  revision_v351.json chains from the v3.5 record and matches the current sources and build copies;
    the eight wire thread inserts are gone from the sources, the build, the manifest and the BOM.
H2  recomputed from the released v3.5.0 bytes (Git b19b3e9): the plate only gains the eight 4.2..6.04 annuli,
    keeps its bounds and hole positions, and each unchanged M5 bolt overlaps it by exactly the declared
    r2.1..2.5 x 9.0 thread-engagement annulus.
H3  negative control: the released v3.5.0 plate fails the tap-drill check.
"""
import csv, hashlib, json, math
from pathlib import Path
import numpy as np
from geometry import bounds
from source_identity import git_bytes, read_bytes
from column_lower_b import GateFailure
from base_review import cylinders
from base_plate import BOLT_THREAD_OVERLAP_MM3


def require(ok, message):
    if not ok: raise GateFailure(message)


def vol(s):
    return sum(x.volume for x in s.solids()) if s is not None else 0.


def drill_check(plate, holes, d):
    c = cylinders(plate)
    require(len(c) == 8 and all(abs(r['radius_mm']-d/2) <= 1e-6 for r in c), f'H2: plate bores are not the {d} M5 tap drill')
    require(sorted((round(r['axis_origin_mm'][0], 6), round(r['axis_origin_mm'][1], 6)) for r in c) == sorted(map(tuple, holes)), 'H2: bore positions changed')
    for r in c: require(np.max(abs(np.array(r['bounds_mm'])[:, 2]-[.75, 10.75])) <= 1e-6, 'H2: bore is not through')
    return c


def review(out, source):
    out, source = Path(out), Path(source); root = Path(__file__).resolve().parents[1]
    rev = json.loads((source/'revision_v351.json').read_text()); rev35 = json.loads((source/'revision_v35.json').read_text())
    m = json.loads((source/'manifest.json').read_text()); base = rev['baseline_git_commit']
    sha = lambda b: hashlib.sha256(b).hexdigest()
    # H1
    for rel, h in rev['changed_files'].items():
        require(rev35['source_files'][rel] == h['before_sha256'] == sha(git_bytes(root, base, rel)), f'H1: does not chain: {rel}')
        if h['after_sha256'] is None: require(not (root/rel).exists(), f'H1: removed file present: {rel}')
        else: require(sha((root/rel).read_bytes()) == h['after_sha256'], f'H1: source differs from revision record: {rel}')
    require((out/'edit_table_up/base_aluminum.step').read_bytes() == (source/'edit_table_up/base_aluminum.step').read_bytes(), 'H1: build copy differs')
    names = {r['name'] for r in m['parts']}
    for n in rev['removed_parts']:
        require(n not in names and not (out/'edit_table_up'/f'{n}.step').exists(), f'H1: removed insert still present: {n}')
    require(m['board']['hole_d'] == 4.2 and m['board']['thread']['tap_drill_mm'] == 4.2 and 'insert' not in m['board'] and m['release'] == 'v3.5.1',
            'H1: manifest is not the v3.5.1 tapped plate')
    require('black anodize' in m['board']['finish']['finish'] and 'chase' in m['board']['finish']['threads'], 'H1: plate finish / thread protection missing')
    from delivery import PACKAGE_NAME
    bom = out/PACKAGE_NAME/'02_purchased/BOM.csv'
    if bom.exists():
        rows = list(csv.DictReader(bom.open(encoding='utf-8-sig')))
        require(not any('insert' in r['CAD_part_IDs'] or 'HELICOIL' in ''.join(r.values()) for r in rows), 'H1: BOM still lists wire thread inserts')
    # H2
    old_d, new_d = rev['change']['plate_bore_d_mm']
    plate = read_bytes((out/'edit_table_up/base_aluminum.step').read_bytes()).solids()[0]
    old_plate = read_bytes(git_bytes(root, base, 'design/source/edit_table_up/base_aluminum.step')).solids()[0]
    drill_check(plate, m['board']['holes'], new_d)
    removed, added = vol(old_plate-plate), vol(plate-old_plate); analytic = 8*math.pi*((old_d/2)**2-(new_d/2)**2)*10
    require(removed <= 1e-6 and abs(added-analytic) <= 1e-3, f'H2: plate change is not exactly the eight annuli: {removed}, {added}')
    require(np.max(abs(np.array(bounds(plate))-np.array(bounds(old_plate)))) <= 1e-9, 'H2: plate bounds changed')
    engagement = []
    for i in range(4):
        n = f'hardware_base_M5_{i}'; bolt = read_bytes((out/'edit_table_up'/f'{n}.step').read_bytes()).solids()[0]
        require((out/'edit_table_up'/f'{n}.step').read_bytes() == git_bytes(root, base, f'design/source/edit_table_up/{n}.step'), f'H2: bolt changed: {n}')
        common = plate & bolt; v = vol(common); cb = np.array(bounds(common)); xy = np.array(bounds(bolt))[:, :2].mean(0)
        require(abs(v-BOLT_THREAD_OVERLAP_MM3) <= 1e-3, f'H2: bolt/plate overlap is not the thread annulus: {n}, {v}')
        require(np.max(abs(cb[:, 2]-[1.75, 10.75])) <= 1e-6 and np.max(abs(cb[:, :2]-[xy-2.5, xy+2.5])) <= 1e-6, f'H2: overlap outside the bore: {n}')
        engagement.append(dict(bolt=n, xy_mm=xy.tolist(), overlap_mm3=v, analytic_mm3=BOLT_THREAD_OVERLAP_MM3, engagement_z_mm=cb[:, 2].tolist()))
    # H3
    try:
        drill_check(old_plate, m['board']['holes'], new_d)
    except GateFailure as exc:
        negative = str(exc)
    else:
        raise GateFailure('H3: v3.5.0 plate unexpectedly passed the tap-drill check')
    result = dict(pass_=True, release='v3.5.1', physical_test_executed=False,
        H1=dict(pass_=True, changed_files=rev['changed_files'], removed_parts=rev['removed_parts']),
        H2=dict(pass_=True, bore_d_mm=new_d, thread=m['board']['thread']['thread'], bores=8, plate_removed_mm3=removed,
                plate_added_mm3=added, analytic_added_mm3=analytic, bolt_thread_engagement=engagement),
        H3=dict(pass_=True, control='released v3.5.0 plate (bores 6.04)', failing_message=negative))
    (out/'validation').mkdir(exist_ok=True)
    (out/'validation/v351_gates.json').write_text(json.dumps(result, indent=2)+'\n')
    print('H1-H3 v3.5.1 tapped-plate gates PASS; negative control:', negative, flush=True)
    return result
