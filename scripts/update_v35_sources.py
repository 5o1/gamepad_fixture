"""Reproduce owner-approved v3.5 sources from the v3.4 Git baseline.

Run with build123d on the designated CAD host. No Git state is changed.
"""
import argparse, hashlib, io, json, math, re, subprocess, sys
from pathlib import Path
import numpy as np
from build123d import (Location, Axis, Helix, Circle, Plane, sweep, import_step,
                       export_stl, GeomType)
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cad'))
from geometry import bounds
from source_identity import git_bytes, location, location_matrix
from part_names import label, export_named_step
from source_fidelity import fidelity, shape


def export_source_step(body,path):
    """Fix only the volatile FILE_NAME timestamp; retain all geometry bytes."""
    export_named_step(body,path)
    data=path.read_bytes()
    data,count=re.subn(rb"(FILE_NAME\(\s*'(?:''|[^'])*',\s*')\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}",rb"\g<1>2026-11-29T00:00:00",data,count=1)
    assert count==1,'Expected one STEP FILE_NAME timestamp'
    path.write_bytes(data)

BASELINE='4f81cb0a8d4439d46807ff2ef284569016047eed'
DELTA=1.65
SLIDER=['slider_upper_jaw','slider_contact_block_L','slider_contact_block_R',
        'pad_upper_jaw','pad_contact_L','pad_contact_R']
CRADLE=['cradle_lower_jaw','cradle_hub','pad_lower_jaw']+[
 'hardware_back_'+p+'_'+t for p in ('upper','lower') for t in ('screw','nut')]+[
 'hardware_joint_'+t+'_'+p for t in ('screw','nut') for p in ('L','R')]
RODS=['guide_rod_1','guide_rod_2']
SPRINGS=['hardware_compression_spring_1','hardware_compression_spring_2']
PRINTS=['cradle_lower_jaw','cradle_hub','slider_upper_jaw',
        'slider_contact_block_L','slider_contact_block_R']

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def spring(x,length):
    # Same open circular wire ends as the delivered 7.5-turn helix.
    height=length-1.1
    path=Helix(pitch=height/7.5,height=height,radius=4.95)
    section=Plane(origin=path.position_at(0),z_dir=path.tangent_at(0))*Circle(.55)
    return sweep(section,path=path,is_frenet=True).rotate(Axis.X,-90).translate((x,62-length+.55,-42))

def main():
 p=argparse.ArgumentParser();p.add_argument('--cradle',type=Path,required=True);p.add_argument('--slider',type=Path,required=True);p.add_argument('--baseline-ref',default=BASELINE);a=p.parse_args()
 assert a.baseline_ref==BASELINE,'Use the recorded v3.4 baseline, never a later HEAD'
 src=ROOT/'design/source';m=json.loads(git_bytes(ROOT,BASELINE,'design/source/manifest.json'))
 old=np.array(m['v3_2_table_from_pad']);pad=location(old);shift=old[:3,1]*DELTA
 new=old.copy();new[:3,3]+=shift
 revision=dict(source_revision='v3.5',release='v3.5.0',baseline_git_commit=BASELINE,
   delta_pad_y_mm=DELTA,delta_table_mm=shift.tolist(),input_files={},placements={},
   historical_v3_4_table_from_pad=old.tolist(),table_from_pad=new.tolist(),
   owner_decisions=dict(version='Source v3.5, unreleased v3.5.0; download links remain v3.4.0',
    geometry='Reviewed R10/10a cradle and R9 slider; no geometry edits except required spring pitch scaling',
    rest_pose='Cradle/hardware/rods fixed; entire slider group translated 1.65 mm along pad +y',
    prints='Nine black PLA Basic 10101 parts; presentation palette is separate',
    pads='Four 2 mm silicone pieces; no back pad',
    hardware='R10 assembly_mid stop positions; M3x10 maximum fully seated upper stop',
    assembly='Glue lower/joint nut flats and frame-hub L faces; upper nut unglued; screws snug only'),
   reviewer_facts=dict(slider_S6_ratios=[.721081764,.400054034,.615740741],R9_added_mm3=504,
    R9_added_region_pad_mm=[[-18,53.62,8],[18,54.62,22]],seat_stop_s_mm=-8.26,rail_gap_mm=.3,
    fully_seated_M3x10_slider_gap_mm=1.03,M3x12_hits=True,combined_review_solids=29),
   review_evidence=dict(travel=dict(source='build/v35/cradle/gate_C5.json',report='build/v35/cradle/REPORT.md'),
    tilt=dict(range_deg=[-134,98],source='build/v35/cradle/gate_C6.json',report='build/v35/cradle/REPORT.md'),
    S6=dict(source='build/v35/slider/gate_S6.json',report='build/v35/slider/REPORT.md'),
    C9=dict(source='build/v35/cradle/gate_C9.json',report='build/v35/cradle/REPORT.md')))
 for folder,rel in [(a.cradle,'build/v35/cradle'),(a.slider,'build/v35/slider')]:
  for f in sorted(folder.iterdir()):
   if f.is_file() and f.suffix in ('.step','.md','.csv','.json'):
    revision['input_files'][rel+'/'+f.name]=digest(f)
 shapes={};parts={r['name']:dict(r) for r in m['parts'] if r['name']!='pad_back'}
 for folder,names in [(a.cradle,CRADLE),(a.slider,SLIDER+RODS)]:
  for n in names:
   f=folder/(n+'.step');s=import_step(f).solids()[0]
   t=np.eye(4)
   if n in SLIDER:s=s.translate(tuple(shift));t[:3,3]=shift
   shapes[n]=s;revision['placements'][n]=dict(input=('build/v35/cradle/' if folder==a.cradle else 'build/v35/slider/')+f.name,matrix=t.tolist())
 revision['owner_decisions'].update({'D1': 'Source v3.5; unreleased v3.5.0; default build/v3.5.0; README downloads remain v3.4.0', 'D2': 'Replace four jaw/pad bodies, add hub/two blocks/ten purchased bodies, remove pad_back; package rods and pitch-adjusted springs', 'D3': 'R10 assembly_mid hardware poses; Xbox blocks fully right; slider group raised 1.65 along guide direction; cradle and rods fixed', 'D4': 'Keep spring wire1.1, OD11, 7.5 total coils and open ends; change pitch for 28.35 rest length; solid-height maximum13; upper-end margin9.5', 'D5': 'All nine prints Black PLA Basic10101; URDF matches print colors; presentations retain six colors plus white hub and blue blocks', 'D6': 'Frame bottom down; hub minus-X down; slider flat top down; block roof-contact faces down; column/sleeve/Hirth print files unchanged', 'D7': 'Use specified English display names and stable original IDs', 'D8': 'Four silicone cuts, thickness2: 56x36.47 with diameter4 at pad x0,z2; 40x20.47; two9.5x14; upper M3x10 maximum seated length', 'D9': 'English assembly instructions: glue lower/joint nut flats and L faces; upper nut unglued; firm-push block fit; screws snug only; no physical test', 'D10': 'Active table_from_pad and controller reference translated by exact guide shift; old transform retained as history', 'D11': 'Reproducible revision script from recorded v3.4 baseline, package hashes, per-body placements and attributed reviewer evidence; retain prior provenance'})
 revision['stop_pose_source']='build/v35/cradle/assembly_mid.step'
 revision['stop_poses_pad_mm']={n:bounds(s.moved(pad.inverse())) for n,s in shapes.items() if n.startswith('hardware_back_')}
 length=62-(32+DELTA);upper_end=7.5
 solid_height=m['parameters']['hardware']['spring_solid_height_max']
 margin=30-upper_end-solid_height
 assert margin>0,f'G7 critical: spring solid-height margin {margin}'
 for i,n in enumerate(SPRINGS):
  shapes[n]=spring((-8.25,8.25)[i],length).moved(pad)
  revision['placements'][n]=dict(input='build/v35/slider/'+n+'.step',matrix=np.eye(4).tolist(),
   exception='D4 spring pitch remodel, not a rigid G1 package copy',wire_mm=1.1,OD_mm=11,total_coils=7.5,end_form='Open circular swept wire ends',pitch_mm=(length-1.1)/7.5)
 revision['springs']=dict(package_nominal_seat_length_mm=30,new_installed_seat_length_mm=length,
   upper_end_package_s_mm=upper_end,travel_above_rest_mm=upper_end-DELTA,
   upper_end_length_mm=30-upper_end,solid_height_max_mm=solid_height,remaining_margin_mm=margin,
   spec_source='design/source/manifest.json: parameters.hardware.spring_solid_height_max',
   modeled_ideal_solid_mm=1.1*7.5,package_source='build/v35/slider/BOM.csv and REPORT.md')
 for n,s in shapes.items():
  s.label=label(n);export_source_step(s,src/'edit_table_up'/f'{n}.step')
  r=parts.get(n,dict(name=n,is_printed=n in PRINTS,fixed_in_base_frame=False,print_rotation_deg=[0,0,0]))
  r.update(display_name=label(n),material='PLA' if r['is_printed'] else ('adhesive_silicone_sheet' if n.startswith('pad_') else 'Steel'),
   solid_volume_mm3=s.volume,valid_solid=s.is_valid,solid_count=len(s.solids()),bounds_mm=bounds(s),note='Owner-approved v3.5 package; see revision_v35.json')
  parts[n]=r
 (src/'edit_table_up/pad_back.step').unlink(missing_ok=True)
 for n in PRINTS:
  # assembly->original pad coordinates, then bed normal as specified in D6.
  turn=Location((0,0,0),(0,-90,0)) if n=='cradle_hub' else Location((0,0,0),(90 if n=='cradle_lower_jaw' else -90,0,0))
  raw=shapes[n].moved(pad.inverse()).moved(turn);lo=np.array(bounds(raw))[0]
  pose=Location(tuple(-lo))*turn*pad.inverse();s=shapes[n].moved(pose);s.label=label(n)
  export_source_step(s,src/'print'/f'{n}.step');export_stl(s,src/'print'/f'{n}.stl',tolerance=.06)
  parts[n].update(print_transform=location_matrix(pose).tolist(),print_aabb_mm=bounds(s),print_bounds_mm=list(np.array(bounds(s))[1]-np.array(bounds(s))[0]))
 for r in parts.values():
  if r['is_printed']:r['material']='PLA'
 m['parts']=sorted(parts.values(),key=lambda r:r['name']);m['historical_v3_4_table_from_pad']=old.tolist()
 m['table_from_pad']=new.tolist()
 # Preserve the historical key unmodified; active consumers use table_from_pad.
 m['design_revision']='v3.5';m['release']='v3.5.0';m['revision_note']='Owner-approved R10 cradle and R9 slider integration; not physically tested'
 m['parameters']['installation'].update(layout_revision='v3.5',guide_x=8.25,slider_spring_seat_y=33.65)
 write(src/'manifest.json',m)
 # Translate the existing controller surface STEP and every existing STL vertex.
 import tempfile
 with tempfile.TemporaryDirectory() as d:
  q=Path(d)/'controller.step';q.write_bytes(git_bytes(ROOT,BASELINE,'design/source/reference/controller_table_up.step'))
  ref=import_step(q).translate(tuple(shift));ref.label=label('controller_reference_SURFACE');export_source_step(ref,src/'reference/controller_table_up.step')
 import trimesh
 mesh=trimesh.load(io.BytesIO(git_bytes(ROOT,BASELINE,'design/source/reference/controller_table_up.stl')),file_type='stl',process=False)
 vertices=mesh.vertices+shift
 # ASCII preserves sub-micron translation, which binary STL float32 cannot.
 lines=['solid controller_reference_SURFACE']
 for tri in mesh.faces:
  points=vertices[tri];normal=np.cross(points[1]-points[0],points[2]-points[0]);norm=np.linalg.norm(normal)
  if norm:normal/=norm
  lines+=['facet normal '+' '.join(format(x,'.17g') for x in normal),'outer loop']
  lines+=['vertex '+' '.join(format(x,'.17g') for x in v) for v in points];lines+=['endloop','endfacet']
 lines+=['endsolid controller_reference_SURFACE'];(src/'reference/controller_table_up.stl').write_text('\n'.join(lines)+'\n')
 # Cutting layout uses x across the sheet and original pad z along its depth.
 svg=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">','<g fill="none" stroke="black" stroke-width="0.15">','<rect x="20" y="30" width="56" height="36.47"/>','<circle cx="48" cy="46.47" r="2"/>','<rect x="100" y="30" width="40" height="20.47"/>','<rect x="20" y="90" width="9.5" height="14"/>','<rect x="60" y="90" width="9.5" height="14"/>','<path d="M20 140h100m-100 -2v4m100 -4v4"/>','</g><g font-family="sans-serif" font-size="3">','<text x="20" y="15">v3.5 silicone cutting templates, 2.0 mm thick; print at 100%, no scaling</text>','<text x="20" y="26">Lower sheet 56 x 36.47, hole diameter 4</text>','<text x="100" y="26">Upper sheet 40 x 20.47</text>','<text x="20" y="86">Block L</text><text x="60" y="86">Block R</text>','<text x="20" y="148">100 mm scale check</text>','<text x="20" y="160">Lower hole: 28 mm from left, 16.47 mm from edge at pad z=-14.47.</text>','</g></svg>']
 (src/'pad_templates_A4.svg').write_text('\n'.join(svg)+'\n')
 # G1 is a one-time package comparison; regular builds verify its bound
 # source hashes and recompute G2-G5/G7 without opening these package paths.
 g1=dict(pass_=True,status='recorded at source revision',parts={},guide_changes={},spring_package_move_proofs={},spring_exception='D4 pitch scaling; installed spring geometry is recomputed in G7')
 for folder,names in [(a.cradle,CRADLE),(a.slider,SLIDER+RODS)]:
  for n in names:
   package=shape(folder/(n+'.step'))
   expected=package.moved(location(revision['placements'][n]['matrix']))
   g1['parts'][n]=fidelity(expected,shape(src/'edit_table_up'/f'{n}.step'))
   if n in RODS:
    with tempfile.TemporaryDirectory() as d:
     q=Path(d)/'baseline.step';q.write_bytes(git_bytes(ROOT,BASELINE,f'design/source/edit_table_up/{n}.step'))
     before=shape(q)
    dx=1.75 if n.endswith('1') else -1.75
    g1['guide_changes'][n]=dict(translation_table_mm=[dx,0,0],proof=fidelity(before.translate((dx,0,0)),package))
 for i,n in enumerate(SPRINGS):
  with tempfile.TemporaryDirectory() as d:
   q=Path(d)/'baseline.step';q.write_bytes(git_bytes(ROOT,BASELINE,f'design/source/edit_table_up/{n}.step'))
   before=shape(q)
  dx=1.75 if i==0 else -1.75
  g1['spring_package_move_proofs'][n]=dict(translation_table_mm=[dx,0,0],proof=fidelity(before.translate((dx,0,0)),shape(a.slider/(n+'.step'))))
 revision['G1']=g1
 revision['export_header_policy']=dict(FILE_NAME_timestamp='2026-11-29T00:00:00',meaning='Fixed source-revision date for deterministic exports, not the wall-clock export time',geometry_bytes_modified=False)
 revision['source_files']={f.relative_to(ROOT).as_posix():digest(f) for f in sorted(src.rglob('*')) if f.is_file() and f.name!='revision_v35.json'}
 write(src/'revision_v35.json',revision)
 provenance=json.loads(git_bytes(ROOT,BASELINE,'design/PROVENANCE.json'))
 write(ROOT/'design/PROVENANCE.json',dict(revision='v3.5',baseline_git_commit=BASELINE,revision_record='design/source/revision_v35.json',source_files=revision['source_files'],previous=provenance))
 print(json.dumps(dict(parts=len(parts),printed=sum(r['is_printed'] for r in parts.values()),springs=revision['springs']),indent=2),flush=True)
if __name__=='__main__':main()
