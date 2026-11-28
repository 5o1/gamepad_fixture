"""Reproduce the owner-requested side-lying print pose without editing the assembly."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from build123d import import_step

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cad'))
from geometry import bounds
from part_names import export_named_step
from source_identity import git_bytes, read_bytes, location, registration, prove_geometry


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--baseline-ref',default='58f3b4a837638b16a8533f486b554bfd8ff73e82')
    args=p.parse_args()
    ref=subprocess.check_output(['git','rev-parse',args.baseline_ref],cwd=ROOT,text=True).strip()
    source=ROOT/'design/source'
    name='column_sleeve'
    old_step=git_bytes(ROOT,ref,f'design/source/print/{name}.step')
    old_stl=git_bytes(ROOT,ref,f'design/source/print/{name}.stl')
    old=read_bytes(old_step).solids()[0]
    before_manifest=json.loads(git_bytes(ROOT,ref,'design/source/manifest.json'))
    previous=next(r for r in before_manifest['parts'] if r['name']==name)
    manifest=json.loads((source/'manifest.json').read_text())
    row=next(r for r in manifest['parts'] if r['name']==name)

    # +90 degrees about old print Y: old right (+X) clevis outer face becomes bed.
    delta=np.eye(4)
    delta[:3,:3]=[[0,0,1],[0,1,0],[-1,0,0]]
    rotated=old.moved(location(delta))
    delta[:3,3]=-np.array(bounds(rotated))[0]
    printable=old.moved(location(delta))
    printable.label=row['display_name']
    export_named_step(printable,source/'print'/f'{name}.step')
    exported=import_step(source/'print'/f'{name}.step').solids()[0]
    identity=prove_geometry(old,exported.moved(location(np.linalg.inv(delta))),name+' inverse print pose')

    # Rotate existing binary STL triangles instead of changing the tessellation.
    count=int.from_bytes(old_stl[80:84],'little')
    dtype=np.dtype([('normal','<f4',(3,)),('vertices','<f4',(3,3)),('attribute','<u2')])
    assert len(old_stl)==84+50*count
    records=np.frombuffer(old_stl,dtype=dtype,offset=84,count=count).copy()
    records['vertices']=records['vertices'].astype(float)@delta[:3,:3].T+delta[:3,3]
    records['normal']=records['normal'].astype(float)@delta[:3,:3].T
    (source/'print'/f'{name}.stl').write_bytes(old_stl[:84]+records.tobytes())

    expected=delta@np.array(previous['print_transform'])
    table=import_step(source/'edit_table_up'/f'{name}.step').solids()[0]
    proof=registration(table,exported,[expected[:3,:3]],name)
    assert np.max(abs(np.array(proof['matrix'])-expected))<=1e-6
    row.update(print_transform=proof['matrix'],print_rotation_deg=list(location(proof['matrix']).orientation),
        print_aabb_mm=bounds(exported),print_bounds_mm=np.ptp(np.array(bounds(exported)),axis=0).tolist(),
        note='Side-lying print pose: outer face of diameter12.5 clevis lug on bed; pivot bores vertical. Support upper lug and sleeve cavity roof; keep pivot bores clear.')
    (source/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    record=dict(part=name,baseline_git_commit=ref,change='Owner-requested rigid print-pose change only',
        previous_print_STEP_sha256=hashlib.sha256(old_step).hexdigest(),
        previous_print_STL_sha256=hashlib.sha256(old_stl).hexdigest(),
        previous_print_to_current_print=delta.tolist(),previous_table_to_print=previous['print_transform'],
        current_table_to_print=proof['matrix'],inverse_pose_geometry_check=identity,
        current_print_STEP_sha256=hashlib.sha256((source/'print'/f'{name}.step').read_bytes()).hexdigest(),
        current_print_STL_sha256=hashlib.sha256((source/'print'/f'{name}.stl').read_bytes()).hexdigest(),
        bed_face='Outer face of the clevis lug with diameter12.5 pivot bore',
        supported_features=['Upper clevis lug underside','Horizontal sleeve cavity roof'],
        blocked_support_features=['Diameter12.5 pivot bore','Diameter8.6 pivot bore'],
        historical_record='revision_validation.json retains the earlier source revision; this record supersedes only the sleeve printing pose',
        physical_print_test_executed=False,slicer_support_layout_validated=False)
    (source/'print_orientation.json').write_text(json.dumps(record,indent=2)+'\n')
    provenance=json.loads((ROOT/'design/PROVENANCE.json').read_text())
    provenance['print_orientation_note']='Owner-requested side-lying column_sleeve print pose; assembly and all other part geometry unchanged. See source/print_orientation.json.'
    provenance['sha256']={f.relative_to(source).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(source.rglob('*')) if f.is_file()}
    (ROOT/'design/PROVENANCE.json').write_text(json.dumps(provenance,indent=2)+'\n')
    from source_identity import check_sleeve_print_pose
    print(json.dumps(check_sleeve_print_pose(source,ROOT),indent=2))


if __name__=='__main__':main()
