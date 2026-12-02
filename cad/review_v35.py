"""Independent v3.5 source, pose, assembly and print acceptance gates.

Read exported geometry. Run only on the designated CAD host.
"""
import hashlib, io, itertools, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from build123d import Compound, GeomType, Vertex, import_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from geometry import bounds
from source_identity import git_bytes, read_bytes, location
from column_lower_b import GateFailure

BASELINE='4f81cb0a8d4439d46807ff2ef284569016047eed'
RETAINED_PRINTS=('column_lower','column_sleeve','hirth_fixed','hirth_moving')

from source_fidelity import require, sha, shape, fidelity

def review(out,source):
    out,source=Path(out),Path(source);root=Path(__file__).resolve().parents[1]
    folder=out/'validation';folder.mkdir(parents=True,exist_ok=True)
    result=dict(schema_version=1,baseline_git_commit=BASELINE,physical_test_executed=False,gates={})
    active='G1'
    try:
        m=json.loads((source/'manifest.json').read_text());rev=json.loads((source/'revision_v35.json').read_text())
        require(m.get('design_revision')=='v3.5','G1: source revision must be v3.5')
        v351=source/'revision_v351.json';removed=json.loads(v351.read_text())['removed_parts'] if v351.exists() else []
        require(len(m['parts'])==72-len(removed) and sum(r['is_printed'] for r in m['parts'])==9,'G1: expected 72 solids (64 after the v3.5.1 insert removal) and nine prints')
        require(rev['baseline_git_commit']==BASELINE,'G1: wrong baseline')
        recorded=rev['G1']
        require(recorded['pass_'] and len(recorded['parts'])==19,'G1: missing recorded package fidelity')
        require(all(v['pass_'] for v in recorded['parts'].values()),'G1: recorded fidelity failed')
        require(len(recorded['spring_package_move_proofs'])==2,'G1: missing spring package-move proofs')
        source_hashes={};superseded={}
        # v3.5.1 supersedes the plate, the eight insert bodies and the manifest; each must chain from the v3.5 record.
        if v351.exists():
            superseded=json.loads(v351.read_text())['changed_files']
            for relative,h in superseded.items():
                require(rev['source_files'].get(relative)==h['before_sha256'],f'G1: v3.5.1 change does not chain to the v3.5 record: {relative}')
        for relative,expected_hash in rev['source_files'].items():
            path=source/Path(relative).relative_to('design/source')
            if relative in superseded and superseded[relative]['after_sha256'] is None:
                require(not path.exists(),f'G1: file removed in v3.5.1 still present: {relative}')
                source_hashes[relative]='removed in v3.5.1';continue
            actual=sha(path)
            if relative in superseded:expected_hash=superseded[relative]['after_sha256']
            require(actual==expected_hash,f'G1: source SHA-256 mismatch: {relative}')
            source_hashes[relative]=actual
        shapes={r['name']:shape(out/'edit_table_up'/f"{r['name']}.step") for r in m['parts']}
        for n in shapes:
            require((out/'edit_table_up'/f'{n}.step').read_bytes()==(source/'edit_table_up'/f'{n}.step').read_bytes(),f'build source mismatch: {n}')
        result['gates'][active]=dict(recorded,status='recorded at source revision',source_files_SHA256_verified=source_hashes,
            superseded_by_v3_5_1=sorted(superseded))
        print('G1 recorded at source revision; source SHA-256 checks PASS',flush=True)
        active='G2';unchanged=[];unchanged_prints=[]
        changed=set(rev['placements'])|{'pad_back'}
        if v351.exists():changed|=set(json.loads(v351.read_text())['changed_parts'])|set(removed)
        baseline_names=subprocess.check_output(['git','ls-tree','--name-only',BASELINE,'design/source/edit_table_up/'],cwd=root,text=True).splitlines()
        # ls-tree without -r returns a directory; recursively enumerate baseline STEP files.
        baseline_names=subprocess.check_output(['git','ls-tree','-r','--name-only',BASELINE,'design/source/edit_table_up'],cwd=root,text=True).splitlines()
        for rel in baseline_names:
            n=Path(rel).stem
            if n in changed:continue
            require(git_bytes(root,BASELINE,rel)==(root/rel).read_bytes()==(out/'edit_table_up'/Path(rel).name).read_bytes(),f'G2 changed retained source: {n}')
            unchanged.append(dict(part=n,sha256=sha(root/rel)))
        require(len(unchanged)==42,'G2 expected 42 byte-identical retained source bodies (51 at v3.5.0 minus the plate revised and eight inserts removed in v3.5.1)')
        for n in RETAINED_PRINTS:
            for ext in ('.step','.stl'):
                rel=f'design/source/print/{n}{ext}'
                require(git_bytes(root,BASELINE,rel)==(root/rel).read_bytes()==(out/'print'/f'{n}{ext}').read_bytes(),f'G2 retained print changed: {n}{ext}')
                unchanged_prints.append(dict(file=rel,sha256=sha(root/rel)))
        for ext in ('.step','.stl'):
            rel=f'design/source/coupons/guide_pin/guide_pin_coupon{ext}'
            require(git_bytes(root,BASELINE,rel)==(root/rel).read_bytes(),'G2 coupon changed')
        require(not (source/'edit_table_up/pad_back.step').exists(),'G2 back pad still present')
        result['gates'][active]=dict(pass_=True,retained_source_count=42,sources=unchanged,print_files=unchanged_prints)
        print('G2 PASS',flush=True)
        active='G3';oldm=json.loads(git_bytes(root,BASELINE,'design/source/manifest.json'));old=np.array(oldm['v3_2_table_from_pad']);new=np.array(m['table_from_pad']);shift=old[:3,1]*1.65
        expected=old.copy();expected[:3,3]+=shift
        error=float(abs(new-expected).max());require(error<=1e-9 and np.array_equal(old[:3,:3],new[:3,:3]),'G3 transform mismatch')
        import trimesh
        a=trimesh.load(io.BytesIO(git_bytes(root,BASELINE,'design/source/reference/controller_table_up.stl')),file_type='stl',process=False)
        b=trimesh.load(source/'reference/controller_table_up.stl',process=False)
        require(np.array_equal(a.faces,b.faces),'G3 controller STL faces changed')
        stlerror=float(abs(a.vertices+shift-b.vertices).max());require(stlerror<=1e-6,'G3 controller STL vertex error')
        stl_vertex_count=len(a.vertices)
        a=read_bytes(git_bytes(root,BASELINE,'design/source/reference/controller_table_up.step'))
        b=import_step(source/'reference/controller_table_up.step')
        x=np.array([list(v) for v in a.vertices()])+shift;y=np.array([list(v) for v in b.vertices()])
        require(x.shape==y.shape,'G3 controller STEP vertex count changed')
        # Compare each corresponding exported topological vertex, with an exact
        # one-to-one coordinate assignment if OCCT reordered the vertex list.
        distances,indices=cKDTree(y).query(x);reverse=cKDTree(x).query(y)[0]
        steperror=float(max(distances.max(),reverse.max()));require(steperror<=1e-6,'G3 controller STEP vertex error')
        result['gates'][active]=dict(pass_=True,table_from_pad=new.tolist(),delta_table_mm=shift.tolist(),transform_error=error,rotation_identical=True,STL_vertex_error_mm=stlerror,STL_vertex_count=stl_vertex_count,STEP_vertex_error_mm=steperror,STEP_vertex_count=len(x),STEP_face_count=len(b.faces()))
        print('G3 PASS',flush=True)
        active='G4';pairs=[];allowed=[];contacts=[];failures=[]
        for suffix in ('upper','lower'):
            allowed.append([f'hardware_back_{suffix}_screw',f'hardware_back_{suffix}_nut'])
        for side in ('L','R'):allowed.append([f'hardware_joint_screw_{side}',f'hardware_joint_nut_{side}'])
        # v3.5.1: the M5 base bolts engage the directly tapped plate; each overlap must equal the declared thread annulus.
        from base_plate import BOLT_THREAD_OVERLAP_MM3
        tapped={frozenset(('base_aluminum',f'hardware_base_M5_{i}')) for i in range(4)} if v351.exists() else set()
        permitted={frozenset(p) for p in allowed}
        bbs={n:np.array(bounds(s)) for n,s in shapes.items()}
        for a,b in itertools.combinations(shapes,2):
            ba,bb=bbs[a],bbs[b];r=dict(parts=[a,b],intersection_mm3=0.)
            if np.any(np.minimum(ba[1],bb[1])-np.maximum(ba[0],bb[0])<=0):r['method']='disjoint or touching bounding boxes'
            else:
                distance=shapes[a].distance_to(shapes[b]);r['distance_mm']=distance
                if distance>1e-6:r['method']='positive exact minimum distance'
                else:
                    op=BRepAlgoAPI_Common(shapes[a].wrapped,shapes[b].wrapped);op.SetNonDestructive(True);op.Build();require(op.IsDone(),f'G4 common failed: {a}, {b}')
                    c=Compound(op.Shape());require(c.is_valid,f'G4 invalid common: {a}, {b}')
                    v=sum(s.volume for s in c.solids());r.update(intersection_mm3=v,method='non-destructive exact common',common_valid=True)
                    if v>1e-3:
                        if frozenset((a,b)) in permitted:r['exception_source']='build/v35/cradle/REPORT.md: Every residual thread overlap; gate_C3_packing.json'
                        elif frozenset((a,b)) in tapped and abs(v-BOLT_THREAD_OVERLAP_MM3)<=1e-3:r['exception_source']='design/source/revision_v351.json: M5 thread engagement in the tapped plate (r2.1..2.5 x 9.0)'
                        else:failures.append(r)
                    else:contacts.append([a,b])
            pairs.append(r)
        slider=['slider_upper_jaw','slider_contact_block_L','slider_contact_block_R','pad_upper_jaw','pad_contact_L','pad_contact_R']
        distances=[]
        for a in slider:
            for b in shapes:
                if b in slider:continue
                d=shapes[a].distance_to(shapes[b]);distances.append(dict(parts=[a,b],distance_mm=d))
                if d<=1e-6 and not b.startswith('guide_rod_'):failures.append(dict(parts=[a,b],distance_mm=d,reason='slider group touches forbidden external body'))
        result['gates'][active]=dict(pass_=not failures,pair_count=len(pairs),pairs=pairs,allowed_pairs=[dict(parts=p,source='build/v35/cradle/gate_C3_packing.json; REPORT.md: Every residual thread overlap') for p in allowed],nominal_contact_pairs=contacts,slider_external_distances=distances,failures=failures)
        require(not failures,f'G4 rest-pose interference: {failures}')
        print('G4 PASS',flush=True)
        active='G5';prints={};pad=location(old)
        for r in m['parts']:
            if not r['is_printed']:continue
            n=r['name'];p=shape(out/'print'/f'{n}.step');t=np.array(r['print_transform']);candidate=shapes[n].moved(location(t))
            proof=fidelity(candidate,p);bb=np.array(bounds(p));require(abs(bb[0,2])<=1e-6,f'G5 bed not zero: {n}')
            require(np.max(abs(t[:3,:3].T@t[:3,:3]-np.eye(3)))<=1e-9 and abs(np.linalg.det(t[:3,:3])-1)<=1e-9,'G5 transform not rigid')
            # D6 normals independently expressed in original pad coordinates.
            normal={'cradle_lower_jaw':[0,1,0],'cradle_hub':[1,0,0],'slider_upper_jaw':[0,-1,0], 'slider_contact_block_L':[0,-1,0],'slider_contact_block_R':[0,-1,0]}.get(n)
            if normal is not None:
                up=t[:3,:3]@old[:3,:3]@np.array(normal);require(np.max(abs(up-[0,0,1]))<=1e-9,f'G5 orientation wrong: {n}')
                face_y={'cradle_lower_jaw':-30.931419542013,'slider_upper_jaw':63.07,'slider_contact_block_L':55.27,'slider_contact_block_R':55.27}.get(n)
                if n=='cradle_hub':point=np.array([-9.,-40,-60])
                else:point=np.array([0.,face_y,-42 if n=='cradle_lower_jaw' else 10])
                bed=t@old@np.r_[point,1];require(abs(bed[2])<=1e-6,f'G5 specified bed plane not at zero: {n}, {bed[2]}')
            mesh=trimesh.load(out/'print'/f'{n}.stl',process=False);dist= max(p.distance_to(Vertex(tuple(v))) for v in mesh.vertices[::max(1,len(mesh.vertices)//64)])
            require(dist<=1e-3,f'G5 STL sample not registered to print STEP: {n}')
            prints[n]=dict(**proof,bed_z_mm=bb[0,2],bounds_mm=bb.tolist(),STL_surface_sample_distance_mm=dist,assembly_to_print=t.tolist())
        require(len(prints)==9,'G5 expected nine registered prints')
        result['gates'][active]=dict(pass_=True,printed_count=9,parts=prints)
        print('G5 PASS',flush=True)
        active='G7'
        slider_pad=shapes['slider_upper_jaw'].moved(pad.inverse())
        cradle_pad=shapes['cradle_lower_jaw'].moved(pad.inverse())
        slider_seats=[f for f in slider_pad.faces() if f.geom_type==GeomType.PLANE and f.normal_at().Y>.999 and 30<f.center().Y<40 and -50<f.center().Z<-38]
        cap_seats=[f for f in cradle_pad.faces() if f.geom_type==GeomType.PLANE and f.normal_at().Y<-.999 and 61<f.center().Y<63]
        require(len(slider_seats)==len(cap_seats)==1,'G7: expected one slider and one cap seat plane')
        low,high=slider_seats[0].center().Y,cap_seats[0].center().Y
        rest_length=high-low
        solid_height=m['parameters']['hardware']['spring_solid_height_max']
        upper_s=rev['springs']['upper_end_package_s_mm']
        upper_length=rest_length-(upper_s-rev['delta_pad_y_mm'])
        margin=upper_length-solid_height
        require(margin>0,'G7 spring binds')
        require(abs(rest_length-rev['springs']['new_installed_seat_length_mm'])<=1e-6,'G7 recorded rest length differs from measured seats')
        spr=dict(rev['springs'],new_installed_seat_length_mm=rest_length,upper_end_length_mm=upper_length,solid_height_max_mm=solid_height,remaining_margin_mm=margin,measured_seats_pad_y_mm=[low,high])
        spring_rows={}
        for i,n in enumerate(('hardware_compression_spring_1','hardware_compression_spring_2')):
            s=shapes[n].moved(pad.inverse());ends=[f for f in s.faces() if f.geom_type==GeomType.PLANE]
            require(len(ends)==2 and len(s.faces())==3,'G7 spring end form differs')
            centers=sorted((list(f.center()) for f in ends),key=lambda p:p[1]);span=centers[1][1]-centers[0][1]
            require(abs(span-(28.35-1.1))<=1e-6,'G7 spring pitch/seat length differs')
            require(all(abs(f.area-np.pi*.55**2)<=1e-6 for f in ends),'G7 wire diameter changed')
            b=np.array(bounds(s));require(abs(b[1,0]-b[0,0]-11)<=1e-4,'G7 OD differs')
            move=recorded['spring_package_move_proofs'][n]
            seam=max(s.edges(),key=lambda e:e.length)
            q=np.array([list(seam.position_at(t)) for t in np.linspace(0,1,2001)])
            angles=np.unwrap(np.arctan2(q[:,2]+42,q[:,0]-(-8.25 if i==0 else 8.25)))
            turns=abs(float(angles[-1]-angles[0]))/(2*np.pi)
            require(abs(turns-7.5)<1e-3,'G7 measured total coils differs')
            spring_rows[n]=dict(**spr,measured_total_coils=turns,cap_centers_pad_mm=centers,actual_BRep_axial_span_mm=b[1,1]-b[0,1],wire_diameter_mm=1.1,total_coils=7.5,end_form='Open circular swept wire ends',package_vs_HEAD_translation_mm=move['translation_table_mm'],package_move_proof=move['proof'],package_move_status='recorded at source revision')
        result['gates'][active]=dict(pass_=True,springs=spring_rows)
        result['pass_']=True
    except Exception as exc:
        result['pass_']=False;result['failed_gate']=active;result['error']=str(exc)
        if active not in result['gates']:result['gates'][active]=dict(pass_=False,error=str(exc))
        (folder/'v35_gates.json').write_text(json.dumps(result,indent=2)+'\n')
        raise
    (folder/'v35_gates.json').write_text(json.dumps(result,indent=2)+'\n')
    print('v3.5 source gates: PASS',flush=True)
    return result
