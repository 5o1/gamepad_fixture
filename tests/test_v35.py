"""Meaningful v3.5 regression checks against exported acceptance evidence."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cad'))
from review_v35 import review, BASELINE
from column_lower_b import GateFailure
from palette import load_palette, part_color, print_filename

class Revision35(unittest.TestCase):
    def test_exported_gate_counts_and_geometry(self):
        out=ROOT/'build/v3.5.1'
        gates=json.loads((out/'validation/v35_gates.json').read_text())
        self.assertTrue(gates['pass_'])
        self.assertEqual(gates['gates']['G1']['status'],'recorded at source revision')
        self.assertEqual(len(gates['gates']['G1']['parts']),19)
        self.assertEqual(len(gates['gates']['G1']['spring_package_move_proofs']),2)
        self.assertEqual(gates['gates']['G2']['retained_source_count'],42)
        self.assertEqual(gates['gates']['G4']['pair_count'],64*63//2)  # v3.5.1: eight inserts removed
        self.assertEqual(gates['gates']['G4']['failures'],[])
        self.assertEqual(gates['gates']['G5']['printed_count'],9)
        for r in gates['gates']['G7']['springs'].values():
            self.assertAlmostEqual(r['new_installed_seat_length_mm'],28.35)
            self.assertAlmostEqual(r['solid_height_max_mm'],13)
            self.assertAlmostEqual(r['remaining_margin_mm'],9.5)

    def test_v34_manifest_is_rejected(self):
        # Real baseline input, not a self-generated fake: a stale v3.4
        # manifest must never silently pass the v3.5 geometry review.
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);source=p/'source';source.mkdir()
            (source/'manifest.json').write_bytes(subprocess.check_output(['git','show',BASELINE+':design/source/manifest.json'],cwd=ROOT))
            (source/'revision_v35.json').write_bytes((ROOT/'design/source/revision_v35.json').read_bytes())
            with self.assertRaisesRegex(GateFailure,'source revision must be v3.5'):
                review(p/'out',source)
            evidence=json.loads((p/'out/validation/v35_gates.json').read_text())
            self.assertFalse(evidence['pass_']);self.assertEqual(evidence['failed_gate'],'G1')
            (ROOT/'build/v3.5.1/validation/negative_v34_manifest.json').write_text(json.dumps(evidence,indent=2)+'\n')

    def test_separate_manufacturing_and_presentation_colors(self):
        p=load_palette();self.assertEqual(len(p['printed_parts']),9)
        for n in p['printed_parts']:
            self.assertEqual(part_color(p,n,True)['hex'],'#000000')
            self.assertTrue(print_filename(p,n).endswith('_PLA_Black_10101.stl'))
        self.assertEqual(part_color(p,'cradle_hub',True,'presentation')['hex'],'#FFFFFF')
        self.assertEqual(part_color(p,'slider_contact_block_L',True,'presentation')['hex'],'#0A2989')
        self.assertEqual(p['rendering_note'],'Presentation colors; the reference build prints every part in black PLA Basic.')

    def test_contact_blocks_ship_on_one_runner(self):
        import zipfile
        from palette import order_filename
        gate=json.loads((ROOT/'build/v3.5.1/validation/print_runner.json').read_text())
        self.assertTrue(gate['pass_'])
        self.assertTrue(all(v<=1e-6 for v in gate['R2_xor_mm3'].values()))
        self.assertTrue(all(g['end_face'] for g in gate['R3_gate_faces']))
        # Xbox setting: right outer end on the channel wall, inner ends touching; only the left outer end is free.
        self.assertEqual(sorted((g['block'][-1],g['slider_hits_of_9'],g['other_block_hits_of_9']) for g in gate['R3_gate_faces']),
                         [('L',0,0),('L',0,9),('R',0,9),('R',9,0)])
        self.assertIn('rejected',gate['R3_negative_control'])
        p=load_palette();runner=order_filename(p,'slider_contact_block_L')
        self.assertEqual(runner,order_filename(p,'slider_contact_block_R'))
        self.assertEqual(runner,'slider_contact_blocks_runner_PLA_Black_10101.stl')
        with zipfile.ZipFile(ROOT/'build/v3.5.1/printing_STL_v3.5.1.zip') as z:
            stls=[n.rsplit('/',1)[-1] for n in z.namelist() if n.endswith('.stl')]
        self.assertEqual(len(stls),8);self.assertIn(runner,stls)
        self.assertFalse([n for n in stls if n.startswith('slider_contact_block_')])

    def test_black_anodized_plate_in_visual_urdf(self):
        # v3.5.1: the plate is matte black anodized; only it leaves the neutral purchased gray.
        import xml.etree.ElementTree as ET
        p=load_palette();self.assertEqual(part_color(p,'base_aluminum',False)['hex'],'#000000')
        self.assertEqual(part_color(p,'hardware_base_M5_0',False)['hex'],p['purchased_parts']['hex'])
        robot=ET.parse(ROOT/'build/v3.5.1/simulation_reference/fixture.urdf').getroot()
        rgba={m.get('name'):m.find('color').get('rgba') for m in robot.findall('material')}
        used={l.get('name'):l.find('visual/material').get('name') for l in robot.findall('link') if l.find('visual') is not None}
        self.assertEqual(rgba[used['base_aluminum']],'0 0 0 1')
        self.assertEqual(used['hardware_base_M5_0'],'purchased_gray')
        self.assertEqual(sum(m=='purchased_gray' for m in used.values()),54)

if __name__=='__main__':unittest.main()
