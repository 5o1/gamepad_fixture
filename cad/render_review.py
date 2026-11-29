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
    for name in ('payload.json','meshes.npz','render_scene.py'):
        assert sha(out/'render_inputs'/name)==record['input_hashes'][name],('recorded render geometry mismatch',name)
    for name in ('colors.json','compose_renders.py'):
        assert sha(out/'render_inputs'/name)==record['composition']['input_hashes'][name],('composition input mismatch',name)
    images={}
    for mode in ('overview','mounted'):
        p=root/'docs/media'/f'{mode}.png';h=sha(p)
        assert h==record['images'][mode]['composed_sha256']==record['images'][mode]['README_sha256']
        assert struct.unpack('>II',p.read_bytes()[16:24])==(2200,2800)
        images[mode]=dict(file=p.relative_to(root).as_posix(),sha256=h)
    assert palette['rendering_note']=='Presentation colors; the reference build prints every part in black PLA Basic.'
    assert palette['printed_parts']['cradle_lower_jaw']['name']=='Cradle frame'
    result=dict(pass_=True,recorded_Blender_assertions_verified=True,Blender_rerun=False,
        current_pose_and_mesh_arrays_match_recorded_render=True,composition_hashes_verified=True,images=images,
        inspection_source='docs/validation/v35-render-record.json',physical_test_executed=False)
    (out/'validation/G8_render.json').write_text(json.dumps(result,indent=2)+'\n')
    print('G8 recorded render and current compositions PASS (no Blender rerun)',flush=True)
    return result
