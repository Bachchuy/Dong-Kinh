"""Unit tests for blender/diag_math.py (pure Python, no Blender required).

Run: python -m unittest tests.test_diag_math
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "blender"))
import diag_math as dm


class DiagMathTests(unittest.TestCase):
    def test_pixel_spacing_hand_example(self):
        # 0.55 m spacing at 800 m, 42 mm lens, 36 mm sensor, 1600 px width -> ~1.28 px
        px = dm.pixel_spacing(0.55, 800.0, 42.0, 36.0, 1600)
        self.assertAlmostEqual(px, 1.2833333, places=4)

    def test_depth_resolution_quadratic(self):
        d1 = dm.depth_resolution(400.0, 0.35)
        d2 = dm.depth_resolution(800.0, 0.35)
        self.assertAlmostEqual(d2 / d1, 4.0, places=6)

    def test_canonical_plane_sign_invariance(self):
        c = (1.0, 2.0, 3.0)
        n1, d1, f1 = dm.canonical_plane((0.0, 3.0, 4.0), c)
        n2, d2, f2 = dm.canonical_plane((0.0, -3.0, -4.0), c)
        self.assertFalse(f1)
        self.assertTrue(f2)
        self.assertEqual(n1, n2)
        self.assertAlmostEqual(d1, d2, places=9)
        self.assertEqual(dm.plane_bucket_key(n1, d1), dm.plane_bucket_key(n2, d2))

    def test_plane_basis_orthonormal(self):
        u, v = dm.plane_basis((1.0, 2.0, 3.0))
        n = dm._norm((1.0, 2.0, 3.0))
        self.assertAlmostEqual(dm._dot(u, n), 0.0, places=7)
        self.assertAlmostEqual(dm._dot(v, n), 0.0, places=7)
        self.assertAlmostEqual(dm._dot(u, v), 0.0, places=7)

    def test_point_in_polygon_square(self):
        sq = [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
        self.assertTrue(dm.point_in_polygon_2d((1.0, 1.0), sq))
        self.assertTrue(dm.point_in_polygon_2d((0.1, 1.9), sq))
        self.assertFalse(dm.point_in_polygon_2d((-0.1, 1.0), sq))
        self.assertFalse(dm.point_in_polygon_2d((2.5, 1.0), sq))
        self.assertFalse(dm.point_in_polygon_2d((1.0, 2.1), sq))

    def test_aabb2d_overlap_area(self):
        a = (0.0, 0.0, 4.0, 4.0)
        self.assertEqual(dm.aabb2d_overlap_area(a, (5.0, 0.0, 7.0, 4.0)), 0.0)
        self.assertAlmostEqual(dm.aabb2d_overlap_area(a, (2.0, 1.0, 6.0, 3.0)), 4.0)
        self.assertAlmostEqual(dm.aabb2d_overlap_area(a, (1.0, 1.0, 3.0, 2.0)), 2.0)


if __name__ == "__main__":
    unittest.main()
