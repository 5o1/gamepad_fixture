"""Check the recorded Blender run and current compositions without rerendering."""
import hashlib,json,struct
from pathlib import Path

def check(out):
    root=Path(__file__).resolve().parents[1];out=Path(out)
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    record=json.loads((root/'docs/validation/v35-render-record.json').read_text())
    manifest=json.loads((root/'design/source/manifest.json').read_text())
    palette=json.loads((root/'config/colors.json').read_text())
    assert record['scene_sha256']=='1ff81e02d4d41dc22e59f14b181d2119851e913c3c955628f74f3d2a0aaa210b'
    assert record['blender']=='4.5.9 LTS' and record['controller_parts']==16
    assert record['device']=='CPU' and record['threads']==32 and record['denoise']
    assert record['render_exit_code']==0 and record['controller_materials_preserved']
    assert record['table_from_pad_mm']==manifest['table_from_pad']
    assert record['printed_part_colors']=={n:c['presentation']['hex'] for n,c in palette['printed_parts'].items()}
    assert {r['mode'] for r in record['renders']}=={'overview','mounted'}
    for r in record['renders']:
        assert r['samples']==64 and min(r['projection_bounds'])>=.03 and max(r['projection_bounds'])<=.97
    v351=root/'design/source/revision_v351.json';retained=None
    if v351.exists():
        # v3.5.1 changes only the plate bores and removes the eight inserts. The README images are retained from the
        # v3.5.0 render; prove that every other mesh array and payload field is identical to the recorded render inputs.
        import numpy as np
        rev=json.loads(v351.read_text());rec=rev['recorded_render'];changed=set(rev['changed_parts']);removed=set(rev['removed_parts'])
        recorded=rec['payload_v3_5_0']
        assert hashlib.sha256((json.dumps(recorded,indent=2)+'\n').encode()).hexdigest()==record['input_hashes']['payload.json'],'stored v3.5.0 payload is not the recorded one'
        arrays=np.load(out/'render_inputs/meshes.npz');names=sorted({k[:-2] for k in arrays.files})
        assert set(names)==set(rec['per_part_sha256'])-removed,('render part set',sorted(set(rec['per_part_sha256'])^set(names)))
        same=[n for n in names if hashlib.sha256(arrays[n+'_v'].tobytes()+arrays[n+'_f'].tobytes()).hexdigest()==rec['per_part_sha256'][n]]
        assert set(names)-set(same)==changed,('unexpected render mesh changes',sorted(set(names)-set(same)))
        payload=json.loads((out/'render_inputs/payload.json').read_text())
        expected=dict(recorded,parts=[p for p in recorded['parts'] if p['name'] not in removed],board=payload['board'])
        assert payload==expected,'payload differs beyond the plate board fields and the removed inserts'
        assert payload['board']['hole_d']==4.2 and 'insert' not in payload['board']
        assert sha(out/'render_inputs/render_scene.py')==record['input_hashes']['render_scene.py']
        retained=dict(images_retained_from='v3.5.0 render',unchanged_meshes=len(same),changed_meshes_not_rerendered=sorted(changed),
                      removed_meshes_not_rerendered=sorted(removed),payload_fields_changed=['board','parts (inserts removed)'])
    else:
        for name in ('payload.json','meshes.npz','render_scene.py'):
            assert sha(out/'render_inputs'/name)==record['input_hashes'][name],('recorded render geometry mismatch',name)
    for name in ('colors.json','compose_renders.py'):
        if name=='colors.json' and retained is not None and sha(out/'render_inputs'/name)!=record['composition']['input_hashes'][name]:
            # v3.5.1 adds only purchased_part_finishes (black anodized plate, used by the visual URDF). Prove the rest is the
            # recorded v3.5.0 palette and that neither render script reads the new key, so the composed images are unaffected.
            import sys;sys.path.insert(0,str(root/'cad'));from source_identity import git_bytes
            recorded=git_bytes(root,rev['baseline_git_commit'],'config/colors.json')
            assert hashlib.sha256(recorded).hexdigest()==record['composition']['input_hashes'][name],'v3.5.0 palette is not the recorded one'
            current=json.loads((out/'render_inputs'/name).read_text());added=current.pop('purchased_part_finishes')
            assert current==json.loads(recorded) and set(added)=={'base_aluminum'},'palette differs beyond the plate finish entry'
            for script in ('render_scene.py','compose_renders.py'):assert 'purchased_part_finishes' not in (out/'render_inputs'/script).read_text()
            retained['palette_keys_added_not_used_by_renders']=['purchased_part_finishes']
        else:assert sha(out/'render_inputs'/name)==record['composition']['input_hashes'][name],('composition input mismatch',name)
    images={}
    for mode in ('overview','mounted'):
        p=root/'docs/media'/f'{mode}.png';h=sha(p)
        assert h==record['images'][mode]['composed_sha256']==record['images'][mode]['README_sha256']
        assert struct.unpack('>II',p.read_bytes()[16:24])==(2200,2800)
        images[mode]=dict(file=p.relative_to(root).as_posix(),sha256=h)
    assert palette['rendering_note']=='Presentation colors; the reference build prints every part in black PLA Basic.'
    assert palette['printed_parts']['cradle_lower_jaw']['name']=='Cradle frame'
    result=dict(pass_=True,recorded_Blender_assertions_verified=True,Blender_rerun=False,
        current_pose_and_mesh_arrays_match_recorded_render=retained is None,v3_5_1_retained_render=retained,composition_hashes_verified=True,images=images,
        inspection_source='docs/validation/v35-render-record.json',physical_test_executed=False)
    (out/'validation/G8_render.json').write_text(json.dumps(result,indent=2)+'\n')
    print('G8 recorded render and current compositions PASS (no Blender rerun)',flush=True)
    return result
