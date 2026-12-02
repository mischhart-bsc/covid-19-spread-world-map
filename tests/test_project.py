"""Data and website checks.  Run from the repository root:  python -m unittest discover -s tests"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import numpy as np  # noqa: E402

from covid_map import analysis, data  # noqa: E402
from covid_map.config import FIGURE_DIR, LEVELS, METRICS  # noqa: E402
from covid_map.interactive import Explorer  # noqa: E402


class ProjectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = data.load_dataset()
        cls.explorer = Explorer(cls.ds)

    def test_table_sizes(self):
        self.assertEqual({k: len(v) for k, v in self.ds.time_data.items()}, {"month": 17316, "week": 74646, "day": 521352})

    def test_borders(self):
        b = self.ds.borders
        swiss = set(b.loc[b.a == "CHE", "b"]) | set(b.loc[b.b == "CHE", "a"])
        self.assertEqual(swiss, {"AUT", "DEU", "FRA", "ITA", "LIE"})
        self.assertEqual(len(b), 327)

    def test_flows_are_non_negative_and_add_up(self):
        month = self.ds.time_data["month"]
        self.assertFalse((month["new_cases"] < 0).any())
        self.assertEqual(self.ds.panel.groupby("iso3")["total_cases"].diff().lt(0).sum(), 0)

    def test_namibia_is_kept(self):
        self.assertIn("NAM", set(self.ds.panel["iso3"]))

    def test_quoted_numbers_match_the_data(self):
        rng = np.random.default_rng(42)
        arrival = analysis.border_arrival(self.ds, rng)
        moran = analysis.moran_series(self.ds, arrival, rng)["moran"]
        findings = json.loads((FIGURE_DIR / "findings.json").read_text(encoding="utf8"))
        self.assertAlmostEqual(arrival["obs"], findings["obs"])
        self.assertAlmostEqual(arrival["p_value"], findings["p_value"])
        self.assertAlmostEqual((moran["I"] > moran["hi"]).mean(), findings["moran_share"])

    def test_every_interactive_combination(self):
        ex = self.explorer
        for level in LEVELS:
            i = len(ex.time_points[level]) // 2
            for metric in METRICS:
                with self.subTest(level=level, metric=metric):
                    ex.make_map(metric, level, i, "Switzerland", "default", "log")
                    ex.map_patch(metric, "Switzerland", "default", level, "log", i)
                    ex.make_timeline(metric, level, i, "top", "Switzerland", "linear", True)
                    ex.make_timeline(metric, level, i, "global", None, "log", False)

    def test_website_has_all_sections_and_figures(self):
        from app.main import create_app

        layout = str(create_app().layout)
        for anchor in ("overview", "explore", "story", "regions", "methods"):
            self.assertIn(f"id='{anchor}'", layout)
        for png in sorted(FIGURE_DIR.glob("*.png")):
            self.assertIn(png.name, layout)
        self.assertEqual(len(list(FIGURE_DIR.glob("*.png"))), 8)


if __name__ == "__main__":
    unittest.main()
