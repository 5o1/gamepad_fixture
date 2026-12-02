"""Build the aluminum base and option B support without modifying source CAD."""
import hashlib
import json
import math
import shutil
from pathlib import Path
import numpy as np
from build123d import Compound, import_step, export_stl
from geometry import box, cyl, bounds
from part_names import label, export_named_step, repair_step_names
from column_lower_b import require
from palette import load_palette

# Historical (v3.4-alu10 .. v3.5.0) wire thread insert; kept so the historical scripts remain importable.
INSERT = dict(manufacturer='Bollhoff', product='HELICOIL Tangfree Free Running',
    part_number='5130 005 0075', thread='M5x0.8 STI (HELICOIL holding thread)',
    length_mm=7.5, recess_mm=.4, installed_envelope_od_mm=6.04, id_mm=5.0,
    sti_drill_mm=5.2, source='https://media.boellhoff.com/files/pdf1/helicoil-tangfree-en-0150.pdf',
    source_pages='16, 18-19', envelope_basis='DHC minimum holding-thread outside diameter, used as nominal installed outer envelope; not free-state diameter 6.25..6.80',
    recess_basis='0.5 pitch selected from manufacturer 0.25..0.5 pitch range')


# v3.5.1: the plate is tapped M5x0.8 directly; no wire thread inserts (owner, 2026-12-02, after the supplier's advice).
THREAD = dict(thread='M5x0.8 ISO metric coarse, tapped through', tolerance_class='6H', tap_drill_mm=4.2, major_mm=5.0,
    minor_min_mm=4.134, through=True, engagement_mm=9.0,
    alloy_note='Threads are cut in the plate: do not use 1xxx pure aluminum; 6061-T6 recommended (5052 acceptable); temper otherwise left to the supplier',
    basis='Nominal internal-thread stripping 80 mm2 at 8 mm engagement: about 13.9 kN in 6061-T6 vs M5 8.8 bolt break 11.35 kN')
# v3.5.1: matte black anodize (owner, 2026-12-02). Coating is far inside the drawing tolerances; geometry is unchanged.
FINISH = dict(finish='Matte black anodize: bead blast, then Type II (sulfuric) black anodize; all surfaces, after machining and deburring',
    threads='Mask the eight M5 threads during anodizing, or chase them with an M5 tap afterward; threads must gauge M5x0.8-6H after finishing',
    basis='ISO 965-1 M5x0.8: minimum 6H/6g pitch-diameter clearance 24 um (6g es). Coating growth t on 60 deg flanks shrinks the internal pitch diameter by about 4t; '
          '10-15 um Type II with roughly 1/3-1/2 growth gives about 12-30 um, enough to consume the clearance; hard oxide in threads can also chip on assembly',
    coating_thickness_note='About 0.01-0.025 mm; inside the +/-0.1 thickness and +/-0.2 outline targets',
    visual_color='#000000 nominal black (config/colors.json purchased_part_finishes); not a measured color')
BOLT_THREAD_OVERLAP_MM3 = math.pi*(2.5**2-2.1**2)*9.0   # modeled bolt r2.5 in the r2.1 tap-drill bore over Z1.75..10.75


def make_plate(thickness=10, hole_d=THREAD['tap_drill_mm']):
    """Plate with the eight bores at the M5 tap drill (v3.5.1); the thread is not modeled.
    v3.4-alu10 to v3.5.0 used hole_d=6.04, the installed STI insert envelope, which is not a machinable bore."""
    plate = box(-120, 120, -130, 0, .75, .75+thickness)
    for x in (-35., 35.):
        for y in (-14., -46., -78., -110.):
            plate -= cyl(hole_d/2, thickness+.2, (x, y, .75+thickness/2))
    return plate


def make(source, out):
    source, out = Path(source).resolve(), Path(out).resolve()
    for n in ('edit_table_up', 'print', 'machining', 'validation', 'reference'):
        (out/n).mkdir(parents=True, exist_ok=True)
    m=json.loads((source/'manifest.json').read_text())
    revision=json.loads((source/'revision_validation.json').read_text())
    rows,shapes=[],{}
    palette=load_palette()
    for r in m['parts']:
        n=r['name'];src=source/'edit_table_up'/f'{n}.step';dst=out/'edit_table_up'/f'{n}.step'
        shutil.copyfile(src,dst)
        s=import_step(dst).solids()[0];s.label=r['display_name'];shapes[n]=s
        row=dict(r)
        if r['is_printed']:row['material']=palette['printing_material']
        rows.append(row)
        if r['is_printed']:
            for ext in ('.step','.stl'):shutil.copyfile(source/'print'/(n+ext),out/'print'/(n+ext))
    shutil.copyfile(source/'edit_table_up/base_aluminum.step',out/'machining/base_aluminum_10.step')
    export_stl(shapes['base_aluminum'],out/'machining/base_aluminum_10_preview.stl',tolerance=.04)
    export_named_step(Compound(label='Fixture [fixture_alu10]',children=list(shapes.values())),out/'assembly.step')
    for kind,printed in (('printed',True),('purchased',False)):
        export_named_step(Compound(label=f'{kind.capitalize()} parts [{kind}_parts]',
            children=[shapes[r['name']] for r in rows if r['is_printed']==printed]),out/f'assembly_{kind}_parts.step')
    fixture=import_step(out/'assembly.step');fixture.label='Fixture [fixture_alu10]'
    controller=import_step(source/'reference/controller_table_up.step')
    controller.label=label('controller_reference_SURFACE')
    export_named_step(Compound(label='Fixture and controller [assembly_alu10]',children=[fixture,controller]),out/'assembly_with_controller.step')
    # Reimported children carry OCCT-mangled labels; restore the canonical ones.
    repair_step_names(out/'assembly_with_controller.step',[r['display_name'] for r in rows]+['Fixture [fixture_alu10]',controller.label,'Fixture and controller [assembly_alu10]'])
    for ext in ('.step','.stl'):
        shutil.copyfile(source/'coupons/guide_pin'/('guide_pin_coupon'+ext),out/'reference'/('guide_pin_coupon'+ext))
        shutil.copyfile(source/'reference'/('controller_table_up'+ext),out/'reference'/('controller_table_up'+ext))
    v35=json.loads((source/'revision_v35.json').read_text())
    changed=set(v35['placements'])|{'pad_back'}
    v351=source/'revision_v351.json'
    if v351.exists():changed|=set(json.loads(v351.read_text())['changed_parts'])
    checks=[dict(part=r['name']) for r in rows if r['name'] not in changed]
    result=dict(design_revision='v3.5',units='mm',parts=rows,board=m['board'],
        table_from_pad_mm=m['table_from_pad'],upper_assembly_translation_mm=[0,0,0],
        pad=dict(nominal_thickness_mm=1,compressed_thickness_mm=.75,modeled_body=False),
        print_count=9,purchased_count=len(rows)-9,solid_count=len(rows),unchanged_sources=checks,
        status='Nominal CAD; no physical strength certification',source_revision_baseline=v35['baseline_git_commit'])
    (out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    shutil.copyfile(source/'revision_validation.json',out/'validation/source_revision.json')
    shutil.copyfile(source/'print_orientation.json',out/'validation/print_orientation.json')
    from review_v35 import review as review_v35
    review_v35(out,source)
    from base_review import review
    review(out,source)
    from review_v351 import review as review_v351
    review_v351(out,source)
    print('Geometry copied from authoritative English sources:',len(rows),'solids',flush=True)
    return result
