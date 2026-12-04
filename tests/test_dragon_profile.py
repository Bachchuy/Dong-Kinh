"""Stdlib tests for data/dragon_profile.json (no Blender needed).

Run: python -m unittest tests.test_dragon_profile
"""
import json, unittest
from pathlib import Path

PROFILE = Path(__file__).resolve().parent.parent / "data" / "dragon_profile.json"


def v(node):
    return node["v"] if isinstance(node, dict) and "v" in node else node


def walk(node, path=""):
    """Yield (path, dict) for every dict that carries an evidence tag."""
    if isinstance(node, dict):
        if "ev" in node:
            yield path, node
        for k, c in node.items():
            yield from walk(c, path + "/" + k)


class DragonProfile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = json.loads(PROFILE.read_text(encoding="utf8"))

    def test_evidence_tags_valid(self):
        tags = list(walk(self.p))
        self.assertGreater(len(tags), 20)
        for path, n in tags:
            self.assertIn(n["ev"], ("A", "B", "C"), path)

    def test_stair_matches_vass(self):
        st = self.p["stair"]
        self.assertEqual(v(st["steps"]), 11)
        self.assertAlmostEqual(v(st["total_width"]), 13.6, places=2)
        self.assertAlmostEqual(v(st["center_lane_clear"]), 4.3, places=2)
        self.assertAlmostEqual(v(st["side_lane_clear"]), 3.85, places=2)
        self.assertAlmostEqual(v(st["run_total"]), 5.08, places=2)

    def test_lane_widths_add_up(self):
        st, dr, lv = self.p["stair"], self.p["dragon_rail"], self.p["long_van_rail"]
        total = v(st["center_lane_clear"]) + 2 * v(dr["thickness"]) + 2 * v(st["side_lane_clear"]) + 2 * v(lv["thickness"])
        self.assertAlmostEqual(total, v(st["total_width"]), delta=0.1)
        # centre-to-centre distance of the two dragon rails
        self.assertAlmostEqual(v(st["center_lane_clear"]) + v(dr["thickness"]), v(st["center_between_dragon_rail_centers"]), delta=0.1)

    def test_dragon_numbers(self):
        dr = self.p["dragon_rail"]
        self.assertEqual(v(dr["form"]), "round_on_top")
        self.assertAlmostEqual(v(dr["base_length"]), 5.08, places=2)
        self.assertAlmostEqual(v(dr["thickness"]), 0.44, places=2)
        self.assertAlmostEqual(v(dr["dragon_length"]), 5.2, places=2)
        self.assertEqual(v(dr["bends"]), 7)
        self.assertIs(v(dr["scales"]), False)  # S10: the body has no scales
        self.assertAlmostEqual(v(dr["body_flatten_out"]), 1.0, places=2)
        self.assertEqual(v(dr["head"]["tusks"]), 2)
        self.assertEqual(v(dr["head"]["lip_curls_per_side"]), 7)
        self.assertEqual(v(dr["mane"]["plumes"]), 3)
        self.assertEqual(v(dr["mane"]["blades_per_plume"]), 6)
        self.assertEqual(v(dr["dorsal_plume_blades"]), 5)
        self.assertEqual(v(dr["legs"]["count"]), 4)
        self.assertEqual(v(dr["legs"]["claws_per_foot"]), 5)
        self.assertEqual(v(dr["clouds"]["lobes_per_cloud"]), 3)
        self.assertEqual(len(v(dr["legs"]["anchors_t"])), 4)
        self.assertEqual(len(v(dr["legs"]["pose"])), 4)

    def test_long_van_numbers(self):
        lv = self.p["long_van_rail"]
        self.assertAlmostEqual(v(lv["base_length"]), 4.64, places=2)
        self.assertAlmostEqual(v(lv["thickness"]), 0.36, places=2)
        self.assertEqual(v(lv["panels"]), 2)

    def test_tables_monotonic(self):
        dr = self.p["dragon_rail"]
        for t in (v(dr["body_radius_table"]), v(dr["head"]["stations"])):
            xs = [row[0] for row in t]
            self.assertEqual(xs, sorted(xs))
            self.assertGreaterEqual(len(t), 4)
        for row in v(dr["body_radius_table"]):
            self.assertGreater(row[1], 0.0)

    def test_budget_sane(self):
        b = self.p["budget"]
        self.assertLess(b["tris_per_dragon_min"], b["tris_per_dragon_max"])


if __name__ == "__main__":
    unittest.main()
