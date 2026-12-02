"""Acceptance checks read actual exported solids, never source constants alone."""
import csv
import json
import sys
import unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cad'))
from base_review import cylinders, seat_check, solid
from base_plate import make_plate
from column_lower_b import GateFailure
from delivery import PACKAGE_NAME, scan_english
from geometry import bounds
from part_names import export_named_step


class AluminumRevision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=ROOT/'build/v3.5.1'
        if not (cls.out/'manifest.json').exists():raise RuntimeError('Run scripts/build.py before the exported-geometry tests')
        cls.m=json.loads((cls.out/'manifest.json').read_text())
        cls.base=solid(cls.out/'edit_table_up/base_aluminum.step')
        cls.lower=solid(cls.out/'edit_table_up/column_lower.step')

    def test_plate_and_flange_seat(self):
        self.assertLess(np.max(abs(np.array(bounds(self.base))-[[-120,-130,.75],[120,0,10.75]])),1e-6)
        seat=seat_check(self.base,self.lower)
        self.assertAlmostEqual(seat['plate_top_z_mm'],10.75,places=6)
        self.assertGreater(seat['contact_area_mm2'],4385)
        holes=cylinders(self.base)
        self.assertEqual(len(holes),8)
        for h in holes:
            self.assertAlmostEqual(h['radius_mm']*2,4.2,places=6)  # M5 tap drill (v3.5.1)
            np.testing.assert_allclose(np.array(h['bounds_mm'])[:,2],[.75,10.75],atol=1e-6,rtol=0)

    def test_counterbore_depth_diameter(self):
        holes=[c for c in cylinders(self.lower) if abs(c['radius_mm']-5.2)<1e-6]
        self.assertEqual(len(holes),4)
        self.assertEqual(sorted((round(h['axis_origin_mm'][0]),round(h['axis_origin_mm'][1])) for h in holes),[(-35,-46),(-35,-14),(35,-46),(35,-14)])
        for h in holes:np.testing.assert_allclose(np.array(h['bounds_mm'])[:,2],[18.75,24.75],atol=1e-6,rtol=0)
        np.testing.assert_allclose(np.array(bounds(self.lower))[:,2],[10.75,86.75],atol=1e-6,rtol=0)

    def test_bolt_thread_and_washer_z(self):
        for i in range(4):
            bolt=solid(self.out/'edit_table_up'/f'hardware_base_M5_{i}.step')
            np.testing.assert_allclose(np.array(bounds(bolt))[:,2],[1.75,26.75],atol=1e-6,rtol=0)
            head=[c for c in cylinders(bolt) if abs(c['radius_mm']-4.25)<1e-6]
            np.testing.assert_allclose(np.array(head[0]['bounds_mm'])[:,2],[21.75,26.75],atol=1e-6,rtol=0)
            for j in range(3):
                washer=solid(self.out/'edit_table_up'/f'hardware_base_top_washer_{i}_{j}.step')
                np.testing.assert_allclose(np.array(bounds(washer))[:,2],[18.75+j,19.75+j],atol=1e-6,rtol=0)
        # v3.5.1: no wire thread inserts; each bolt engages 9.0 mm of the M5-tapped plate, and that overlap is exactly
        # the declared r2.1..2.5 thread annulus (it fails for the v3.5.0 6.04 bores, which give no overlap at all).
        from base_plate import BOLT_THREAD_OVERLAP_MM3
        self.assertFalse(list((self.out/'edit_table_up').glob('hardware_base_insert_*.step')))
        for i in range(4):
            bolt=solid(self.out/'edit_table_up'/f'hardware_base_M5_{i}.step')
            common=self.base&bolt
            self.assertAlmostEqual(sum(s.volume for s in common.solids()),BOLT_THREAD_OVERLAP_MM3,places=3)
            self.assertAlmostEqual(10.75-bounds(bolt)[0][2],9.0,places=6)

    def test_retained_geometry_and_source_copies(self):
        # v3.4's 34 upper bodies included the former slider. v3.5 retains
        # 51 complete v3.4 bodies byte for byte and deliberately revises it;
        # v3.5.1 also revises the plate and removes the eight inserts, leaving 42.
        import subprocess
        names=[r['part'] for r in self.m['unchanged_sources']]
        self.assertEqual(len(names),42);self.assertNotIn('slider_upper_jaw',names);self.assertNotIn('base_aluminum',names)
        for n in names:
            rel=f'design/source/edit_table_up/{n}.step'
            before=subprocess.check_output(['git','show',self.m['source_revision_baseline']+':'+rel],cwd=ROOT)
            self.assertEqual(before,(ROOT/rel).read_bytes())
        from source_identity import check_sleeve_print_pose
        self.assertTrue(check_sleeve_print_pose(ROOT/'design/source',ROOT)['pass_'])
        for r in self.m['parts']:
            n=r['name']
            self.assertEqual((ROOT/'design/source/edit_table_up'/f'{n}.step').read_bytes(),(self.out/'edit_table_up'/f'{n}.step').read_bytes())
            if r['is_printed']:
                for ext in ('.step','.stl'):
                    self.assertEqual((ROOT/'design/source/print'/(n+ext)).read_bytes(),(self.out/'print'/(n+ext)).read_bytes())

    def test_package_has_no_CJK_including_STEP_escapes(self):
        self.assertTrue(scan_english(self.out/PACKAGE_NAME)['pass_'])

    def test_negative_control_plate_9_fails_contact(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'plate_9.step';export_named_step(make_plate(9),path)
            with self.assertRaisesRegex(GateFailure,r'plate top Z=9.750000, flange bottom Z=10.750000, gap=1.000000 mm'):
                seat_check(solid(path),self.lower)


if __name__=='__main__':unittest.main()
