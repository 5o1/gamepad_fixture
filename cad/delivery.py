"""English manufacturing, purchasing and rendering delivery for v3.5."""
import csv
import fnmatch
import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path
from build123d import Location, import_step
from part_names import export_named_step, label
from palette import load_palette, print_filename, order_filename, runner_of, RUNNERS

RELEASE = 'v3.5.1'
PACKAGE_NAME = 'gamepad_fixture_'+RELEASE
TEXT_SUFFIXES = {'.md','.txt','.csv','.json','.step','.stp','.dxf','.svg','.xml','.urdf','.py','.cmake'}
CJK = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3040-\u30ff\uac00-\ud7af]')


def decoded_step(text):
    for marker, encoding in (('2','utf-16-be'),('4','utf-32-be')):
        text = re.sub(r'\\X'+marker+r'\\([0-9A-Fa-f]+)\\X0\\',
                      lambda m:bytes.fromhex(m.group(1)).decode(encoding), text)
    return text


def scan_english(folder):
    checked=[];problems=[]
    for f in sorted(Path(folder).rglob('*')):
        rel=f.relative_to(folder).as_posix()
        if CJK.search(rel):problems.append(rel+': filename')
        if not f.is_file():continue
        if f.suffix.lower() in TEXT_SUFFIXES or f.name in ('LICENSE','SHA256SUMS','CMakeLists.txt'):
            text=f.read_text(encoding='utf-8-sig')
            if f.suffix.lower() in ('.step','.stp'):text=decoded_step(text)
            if CJK.search(text):problems.append(rel+': text')
            checked.append(rel)
        if f.suffix == '.pdf':
            import subprocess
            text=subprocess.check_output(['pdftotext',str(f),'-'],text=True)
            if CJK.search(text):problems.append(rel+': PDF text')
            checked.append(rel)
    if problems:raise RuntimeError('CJK remains in delivery: '+repr(problems))
    return dict(pass_=True,checked_files=len(checked),files=checked,problems=problems,
                STEP_unicode_escapes_decoded=True,PDF_text_extracted=True)


def archive(folder, destination, exclude_cad=False):
    with zipfile.ZipFile(destination,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.rglob('*')):
            if f.is_file() and not (exclude_cad and f.relative_to(folder).parts[0]=='CAD'):
                z.write(f,f.relative_to(folder).as_posix())


def package(out):
    out=Path(out);m=json.loads((out/'manifest.json').read_text());repo=Path(__file__).resolve().parents[1]
    palette=load_palette()
    stage=out/PACKAGE_NAME
    if stage.exists():shutil.rmtree(stage)
    stage.mkdir()
    def cp(src,rel):
        dst=stage/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    def write(rel,text):
        dst=stage/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(text,encoding='utf-8')
    def table(rel,head,rows):
        dst=stage/rel;dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(head);w.writerows(rows)
    definitions=[
        ('B01','Aluminum base plate',1,'Custom GP-FIX-ALU10-B; 240x130x10; 8 x M5x0.8 tapped through (tap drill 4.2), no thread inserts; not 1xxx pure aluminum, 6061-T6 recommended; matte black anodize (mask or chase threads, 6H after finishing)','Base; flat underside','base_aluminum'),
        ('B02','Column mounting bolts',4,'ISO 4762 M5x20 class 8.8, socket head, fully threaded','Front two mounting rows; no bottom nuts','hardware_base_M5_*'),
        ('B03','Column mounting washers',12,'ISO 7089 M5, steel, ID5.3 / OD10 / thickness1','Three per bolt inside flange counterbores','hardware_base_top_washer_*'),
        ('B06','Steel guide rods',2,'ISO 2338 diameter6 h8 x100, unhardened; source example KILLICH 23381006100','Guide rods through cap, springs and slider','guide_rod_*'),
        ('B07','Compression springs',2,'OD11 / wire1.1 / free length40; target k=2 N/mm; solid length<=13; supplier SKU unselected','Installed rest length28.35; upper end22.5; margin9.5 above specified solid height13; supplier to confirm force/displacement','hardware_compression_spring_*'),
        ('B08','Pivot bolt',1,'ISO 4017 M8x100 class8.8 fully threaded steel; AF13; head5.3','Through clevis lugs, Hirth discs and cradle','hardware_M8_axis_bolt'),
        ('B09','Large pivot washers',3,'ISO 7093 type M8; steel; ID8.4 / OD24 / thickness2','Bolt side, cradle hub and sleeve side','hardware_M8_washer_*;hardware_M8_hub_washer'),
        ('B10','Sliding steel sleeve',1,'Machined steel OD12 / ID8.4 / length22; flat deburred ends','Pivot right side; assembly X11..33; projects4','hardware_M8_sliding_sleeve'),
        ('B11','Through-thread star knob',1,'Ganter DIN 6336-KT-40-M8-D; PA body, steel insert; M8 THROUGH; OD40; height25','Pivot lock; do not substitute blind-thread knob','hardware_M8_star_knob_envelope'),
        ('B12','Height-lock bolt',1,'ISO 4017 M6x70 class8.8 fully threaded steel; AF10','Through gusset plates, sleeve and inner column; three height settings','hardware_M6_height_bolt'),
        ('B13','Height-lock nut',1,'DIN 985 M6x1 steel nylon locknut; AF10; nominal envelope height6','Height-lock bolt end; confirm purchased dimensions','hardware_M6_locknut'),
        ('B14','Height-lock washers',2,'ISO 7093 type M6; steel; ID6.4 / OD18 / thickness1.6','One per height-lock side','hardware_M6_washer_*'),
        ('B15','Fixed Hirth mounting bolts',3,'ISO 4762 M3x12 class8.8 steel socket head','Fixed disc to left clevis lug; 0/120/240 degrees','hardware_fixed_ring_M3_*'),
        ('B16','Moving Hirth mounting bolts',3,'ISO 4762 M3x20 class8.8 steel socket head','Moving disc to cradle; 60/180/300 degrees','hardware_moving_ring_M3_*'),
        ('B17','Hirth mounting nuts',6,'DIN 934 M3 historical ISO 4032 dimensions; AF5.5 / height2.4; steel','Three fixed and three moving disc hex pockets','hardware_fixed_ring_nut_*;hardware_moving_ring_nut_*'),
        ('B18','Controller pad stock',1,'Self-adhesive silicone sheet thickness2; suggested minimum100x100; cut four pieces: 56x36.47 with diameter4 hole at x0,z2; 40x20.47; two9.5x14','Jaws and contact blocks; no back pad; use full-size A4 template','pad_*'),
        ('B19','Table clamps',2,'C clamps; opening>=50; suggested foot diameter>=20; supplier SKU unselected','Clamp plate to nominal25 thick tabletop, 10..20 from edge; not modeled',''),
        ('B20','Anti-slip base pad',1,'Compatible silicone/non-slip sheet 240x130x1 nominal; cut as needed','Compressed thickness0.75 nominal; not modeled; verify actual compression',''),
        ('O01','Optional guide-cap heat-set inserts',2,'M3; OD4.6 / length4; existing pilot4.1','Optional guide rod retention; not installed by default',''),
        ('O02','Optional flat-point set screws',2,'DIN 913 M3x6, flat-point socket','Use with O01 only; not installed by default',''),
    ]
    definitions += [
        ('B21','Upper back stop screw',1,'ISO 4762 M3x10; longest fully seated upper stop; M3x12 hits slider','Front counterbore; no longer screw','hardware_back_upper_screw'),
        ('B22','Upper back stop nut',1,'ISO 4032 M3, AF5.5 x2.4','Top-entry slot; NOT glued','hardware_back_upper_nut'),
        ('B23','Lower back stop screw',1,'M3, reference length20; type and tip chosen by owner','Thread from below; bare reference envelope','hardware_back_lower_screw'),
        ('B24','Lower back stop nut',1,'ISO 4032 M3, AF5.5 x2.4','Glue flats into floor pocket; keep threads clear','hardware_back_lower_nut'),
        ('B25','Frame-hub joint screws',2,'ISO 4762 M3x10','L-joint; snug only','hardware_joint_screw_*'),
        ('B26','Frame-hub joint nuts',2,'ISO 4032 M3, AF5.5 x2.4','Glue flats; glue L faces; cure before loading','hardware_joint_nut_*'),
        ('B27','Joint adhesive',1,'Adhesive compatible with PLA and metal; select and test physically','Lower/joint nut flats and frame-hub L faces; threads clear',''),
    ]
    bom=[];covered=[]
    for ident,title,qty,spec,use,patterns in definitions:
        ids=[r['name'] for r in m['parts'] if not r['is_printed'] and any(fnmatch.fnmatchcase(r['name'],p) for p in patterns.split(';') if p)]
        covered.extend(ids);bom.append([ident,title,qty,'each' if ident!='B18' else 'sheet',spec,use,
                                       'optional; not installed' if ident.startswith('O') else 'required',';'.join(ids) or 'not modeled'])
    assert len(covered)==len(set(covered)) and set(covered)=={r['name'] for r in m['parts'] if not r['is_printed']}
    head=['item','name','quantity','unit','specification','use_and_position','status','CAD_part_IDs']
    table('02_purchased/BOM.csv',head,bom)
    write('02_purchased/BOM.md','# Purchasing list\n\nDimensions in mm. '+str(m['purchased_count'])+' modeled purchased bodies; sheet stock, clamps and optional items are separate.\n\n| '+' | '.join(head)+' |\n|'+'|'.join('---' for _ in head)+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in bom)+'\n')
    prints=[]
    for r in m['parts']:
        n=r['name']
        if r['is_printed']:
            if runner_of(n) is None:cp(out/'print'/(n+'.stl'),'01_printed/STL/'+print_filename(palette,n))
            cp(out/'print'/(n+'.step'),'01_printed/CAD/'+print_filename(palette,n,'.step'))
            orientation={'column_lower':'Registered option B orientation; bed Z0',
                         'column_sleeve':'Side lying; diameter12.5 lug outer face on bed; pivot bores vertical; height58 mm'}.get(n,{'cradle_lower_jaw':'Lower-jaw bottom face on bed; guide bores vertical','cradle_hub':'Minus-X face on bed; pivot bore vertical','slider_upper_jaw':'Flat top on bed; channel opening upward','slider_contact_block_L':'9.5 x14 roof-contact face on bed; height3','slider_contact_block_R':'9.5 x14 roof-contact face on bed; height3'}.get(n,'Unchanged source orientation'))
            if runner_of(n):orientation='On the contact-block runner: '+orientation+'; break off and sand both end faces flat'
            prints.append([n,r['display_name'],1,palette['printing_material'],order_filename(palette,n),orientation])
        else:
            cp(out/'edit_table_up'/(n+'.step'),'02_purchased/CAD/'+n+'.step')
    table('01_printed/print_list.csv',['part_ID','name','quantity','material','STL_file','orientation'],prints)
    for name,parts in RUNNERS.items():
        cp(out/'print_runner'/(name+'.stl'),'01_printed/STL/'+order_filename(palette,parts[0]))
        cp(out/'print_runner'/(name+'.step'),'01_printed/CAD/'+order_filename(palette,parts[0],'.step'))
    board=import_step(out/'edit_table_up/base_aluminum.step').moved(Location((120,130,-.75)))
    board.label=label('base_aluminum')
    machining=stage/'02_purchased/base_plate/CAD/base_aluminum_10.step';machining.parent.mkdir(parents=True,exist_ok=True)
    export_named_step(board,machining)
    cp(out/'machining/base_aluminum_10.dxf','02_purchased/base_plate/CAD/base_aluminum_10.dxf')
    for f in (out/'machining/paper').iterdir():cp(f,'02_purchased/base_plate/drawings/'+f.name)
    cp(repo/'design/source/pad_templates_A4.svg','02_purchased/pads/pad_templates_A4.svg')
    for n in ('assembly.step','assembly_with_controller.step','assembly_printed_parts.step','assembly_purchased_parts.step'):cp(out/n,'03_assembly/'+n)
    cp(out/'reference/controller_table_up.step','03_assembly/controller_reference.step')
    cp(out/'reference/guide_pin_coupon.step','04_validation/guide_pin_coupon.step')
    cp(out/'reference/guide_pin_coupon.stl','04_validation/guide_pin_coupon.stl')
    for f in (out/'validation').glob('*.json'):cp(f,'04_validation/'+f.name)
    cp(out/'bolt_strength/results.json','04_validation/steel_bolt_screening.json')
    cp(out/'manifest.json','manifest.json')
    cp(repo/'design/source/revision_v35.json','04_validation/source_revision_v35.json')
    for source,target in [('color_reference','01_printed'),('simulation_reference','05_simulation_and_rendering/URDF'),('render_inputs','05_simulation_and_rendering/render_inputs')]:
        for f in (out/source).rglob('*'):
            if f.is_file():cp(f,target+'/'+f.relative_to(out/source).as_posix())
    for n in ('LICENSE','THIRD_PARTY_NOTICES.md'):
        for directory in ('','01_printed/','02_purchased/base_plate/'):
            cp(repo/n,directory+n)
    write('README.md',"""# Gamepad fixture v3.5.1

Nine Black Bambu Lab PLA Basic 10101 prints in eight STL files (the two contact blocks share one runner), 55 purchased CAD bodies, 64 assembly solids. STL units are millimeters. Use the supplied bed-zeroed print poses; filenames include material and print color. The controller is a CC BY 4.0 surface reference and is not a printable solid.

Send the printing bundle to the printing center and the aluminum manufacturing bundle to the plate supplier. The 240 x130 x10 aluminum plate has eight M5x0.8 holes tapped directly, with no thread inserts. Do not use 1xxx pure aluminum; 6061-T6 is recommended. Finish: matte black anodize, with the threads masked or chased afterward. See the itemized BOM, silicone cutting templates and assembly instructions.

The visual URDF uses black print colors, a black anodized plate and neutral-gray other purchased parts. Rendering inputs use separate presentation colors. Presentation colors; the reference build prints every part in black PLA Basic. Supply the unchanged approved Blender scene separately.

v3.5.1 fixes the aluminum plate: v3.5.0 modeled the eight bores at 6.04 mm, the installed insert envelope, which is not a machinable bore. On the supplier's advice the plate is now tapped M5x0.8 directly: the STEP, DXF and drawings give the 4.2 mm tap drill, the thread is not modeled, and the eight wire thread inserts are removed. The finish is matte black anodize. The two small contact blocks now print on one runner (break off at assembly). Do not machine from v3.5.0 plate files. All printed parts are unchanged.

This revision has not been printed or physically tested. Nominal CAD validation is not strength, creep, glue, torque or manufacturing certification. Review the validation JSONs.
""")
    write('01_printed/instructions.md',"""# Printing instructions

Print the eight STL files in STL/, one each, in Black Bambu Lab PLA Basic 10101. They make nine parts: the two contact blocks (0.4 cm3 each, too small to order separately) share one Gunpla-style runner, a 31 x 24 x 3 frame with three 2 x 1 x 1 gates. Break the blocks off at assembly, trim the gate nubs and sand both 14 x 3 end faces of each block flat: the gates sit on these end faces, and with both blocks pushed right (Xbox setting) the right block's outer end rests on the channel end wall and the two inner ends touch each other. The gates never touch the friction-fit sides, the roof-contact face or the pad face. Their separate STEP files remain in CAD/. STL units are millimeters. Use print_list.csv, print_colors.csv and the swatch PDF. Source STEP and STL bodies are rigidly registered to assembly geometry and bed-zeroed. Source filenames retain stable IDs; delivery filenames include PLA_Black_10101.

Frame: lower-jaw bottom face on the bed, with guide bores vertical. Hub: minus-X face on the bed, with pivot bore vertical. Slider: flat top on the bed, with channel opening upward. Blocks (on the runner): 9.5 x14 roof-contact face on the bed, 3 mm tall. The column base, side-lying sleeve and two Hirth discs keep the v3.4 poses. Keep Hirth teeth upward; the existing tooth layer recommendation is 0.08-0.12 mm.

Support the sleeve's floating lug and cavity roof, and check frame cross holes/windows and slider overhangs in the slicer. Leave guide and pivot bores clear. Package support-area/wall surveys are nominal geometry, not a validated sliced support plan. The printing center selects process settings. Sand the nominal-fit contact blocks for firm-push retention; loose blocks can drop out.

No physical PLA printing, fit, strength, creep or drop test has been performed for v3.5. The guide-pin coupon is separate from the nine production parts. Presentation colors in images do not describe print filament.
""")
    cp(repo/'docs/assembly.md','02_purchased/cradle_slider_assembly.md')
    write('02_purchased/base_plate/machining_instructions.md','''# Aluminum plate machining

Make one 240 x 130 x 10 mm aluminum plate. The threads are cut directly in the plate, so do not use 1xxx (pure) aluminum; 6061-T6 is recommended (5052 is acceptable). Temper is otherwise left to the supplier. The machining STEP has bounds X0..240, Y0..130, Z0..10; the assembly STEP is translated by (-120,-130,+0.75). Use the hole table and drawings. The STEP bores and DXF circles are the 4.2 mm M5 tap drill; the thread is not modeled.

At all eight positions, drill diameter 4.2 through and tap M5x0.8 (ISO metric coarse, 6H) through with a standard tap. No thread inserts are used. Deburr both ends of every hole; a small countersink chamfer is acceptable, but do not add counterbores or flat-bottom pockets. Gauge the M5 threads with the supplier's appropriate tooling. (v3.5.0 plate files showed 6.04 mm bores and specified STI threads with wire inserts: do not use them.)

Finish: matte black anodize (bead blast, then Type II sulfuric black anodize) on all surfaces, after machining and deburring. Protect the threads: mask the eight M5 threads during anodizing, or chase them with an M5 tap afterward. The threads must gauge M5x0.8-6H after finishing. Reason: anodic coating grows on the thread flanks and narrows an M5 thread by roughly 0.01-0.03 mm, which can use up the whole 6H/6g clearance; hard oxide in the threads can also chip when the bolts are fitted. The coating thickness (about 0.01-0.025 mm) is otherwise inside the drawing tolerances.

The M5x20 column bolts engage 9.0 mm of the plate thread and stop 1.0 mm above the underside. The underside is flat, without counterbores; no bottom washers or nuts. Drawing tolerance targets require supplier confirmation.

H01/H02/H05/H06 (assembly Y-14/-46) are active. H03/H04/H07/H08 are rear-shift spare positions, tapped the same way; shifting the column would change the controller Y frame.
''')
    write('02_purchased/assembly_instructions.md','''# Base joint assembly and inspection

Use the revised column base only: flange bottom Z10.75, top Z24.75, four diameter10.4 counterbores depth6 ending at Z18.75. Place three ISO 7089 M5 washers (OD10, ID5.3, thickness1 each) in each counterbore. Fit four M5x20 ISO 4762 class8.8 bolts at the accepted front two rows, keeping the CAD index mapping.

Nominal washer stack is Z18.75..21.75; head bearing Z21.75 and head top Z26.75; tip Z1.75. Each bolt engages 9.0 mm of the tapped M5 plate thread (Z1.75..10.75) and remains 1.0 mm above the plate underside. Heads project 2 mm above the flange and remain clear of the gusset plates by nominal geometry. No bottom hardware is installed.

Measure stock thickness, printed flange, counterbore floors, washer stack and bolt length; verify full engagement and no underside protrusion. Inspect flange seating before tightening. There is no experimentally qualified M5 torque or preload; do not transfer all-metal torque tables to the printed flange. Steel bolt screening does not certify aluminum thread stripping, PLA preload/creep, table clamps or overall joint capacity.

Fit the nominal 1 mm anti-slip pad and verify its actual compression; the CAD offset is 0.75 mm. Use two table clamps as specified in the BOM. The base and M6 teardrop height holes are unchanged. Follow cradle_slider_assembly.md for the revised upper assembly and controller pose. Do not substitute new hole shapes.

Tools: 4 mm hex key (M5), 2.5 mm hex key (M3), two 10 mm wrenches (M6), 13 mm wrench/torque adapter (M8), calipers and an M5 thread gauge. The prior 1.2 N m M8 target is not an M5 base torque instruction.
''')
    for archive_name,folder,exclude in [('printing_STL_'+RELEASE+'.zip','01_printed',True),('aluminum_manufacturing_'+RELEASE+'.zip','02_purchased/base_plate',False),('simulation_URDF_'+RELEASE+'.zip','05_simulation_and_rendering/URDF',False),('render_inputs_'+RELEASE+'.zip','05_simulation_and_rendering/render_inputs',False)]:
        archive(stage/folder,out/archive_name,exclude)
        cp(out/archive_name,archive_name)
    english=scan_english(stage)
    (out/'validation/english_package.json').write_text(json.dumps(english,indent=2)+'\n')
    cp(out/'validation/english_package.json','04_validation/english_package.json')
    files=[f.relative_to(stage).as_posix() for f in sorted(stage.rglob('*')) if f.is_file()]
    table('file_index.csv',['file','purpose'],[[n,'Manufacturing, assembly or reference; see directory instructions'] for n in files+['file_index.csv','SHA256SUMS']])
    hashes=[hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(stage).as_posix() for f in sorted(stage.rglob('*')) if f.is_file()]
    write('SHA256SUMS','\n'.join(hashes)+'\n')
    archive(stage,out/(PACKAGE_NAME+'.zip'))
    print('Package ready:',stage,flush=True)
    return stage
