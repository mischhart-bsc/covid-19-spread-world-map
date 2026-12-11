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
from covid_map.config import (COLOR_MODES, FIGURE_DIR, LEVELS, MEASURE_ARMS, METRICS, VISION_ARMS,  # noqa: E402
                              metric_key)
from covid_map.interactive import Explorer, colorscale_for  # noqa: E402


class ProjectTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = data.load_dataset()
        cls.explorer = Explorer(cls.ds)

    def test_table_sizes(self):
        self.assertEqual({k: len(v) for k, v in self.ds.time_data.items()}, {"month": 17316, "week": 74646, "day": 521352, "year": 1638})

    def test_borders(self):
        b = self.ds.borders
        swiss = set(b.loc[b.a == "CHE", "b"]) | set(b.loc[b.b == "CHE", "a"])
        self.assertEqual(swiss, {"AUT", "DEU", "FRA", "ITA", "LIE"})
        self.assertEqual(len(b), 318)
        neighbours = lambda iso: set(b.loc[b.a == iso, "b"]) | set(b.loc[b.b == iso, "a"])
        self.assertEqual(neighbours("GBR"), {"IRL"})              # land borders only, no sea links
        self.assertNotIn("BRA", neighbours("FRA"))                # French Guiana is reported separately
        self.assertEqual(neighbours("SOM"), {"DJI", "ETH", "KEN"})  # including Somaliland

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

    def test_selectors_reach_every_metric_and_colour_mode(self):
        reached = {metric_key(value, basis) for _, value, _ in MEASURE_ARMS for basis in ("per100k", "total")}
        self.assertEqual(reached, set(METRICS))
        self.assertEqual({v for _, v, _ in VISION_ARMS} | {"default"}, set(COLOR_MODES))

    def test_year_totals_equal_the_final_cumulative_counts(self):
        year = self.ds.time_data["year"]
        last = self.ds.panel.sort_values("date").groupby("iso3")["total_cases"].last().sum()
        self.assertEqual(year["new_cases"].sum(), last)

    def test_without_hover_info_only_the_country_name_is_shown(self):
        ex = self.explorer
        view = ("cases_per_100k", None, "default", "month", "linear", 3)
        _, _, key = ex.map_update(None, *view)
        patch, _, new_key = ex.map_update(key, *view, details=False)
        self.assertIsNotNone(new_key)  # switching the box rebuilds the hover text
        changes = {tuple(op["location"]): op["params"].get("value") for op in patch.to_plotly_json()["operations"]}
        self.assertEqual(changes[("data", 0, "hovertemplate")], "%{customdata[0]}<extra></extra>")

    def test_changing_the_time_resolution_keeps_the_date(self):
        ex = self.explorer
        for old, label, new, expected in (("month", "2021-02", "day", "2021-02-01"),
                                          ("day", "2021-02-15", "month", "2021-02"),
                                          ("month", "2021-02", "year", "2021"),
                                          ("year", "2021", "month", "2021-01"),
                                          ("year", "2021", "day", "2021-01-01"),
                                          ("month", "2020-01", "day", ex.time_points["day"][0])):
            with self.subTest(old=old, label=label, new=new):
                idx = ex.same_date(old, ex.time_points[old].index(label), new)
                self.assertEqual(ex.time_points[new][idx], expected)

    def test_no_data_is_a_grey_step_that_zero_cannot_reach(self):
        ex = self.explorer
        level, metric = "month", "new_cases_per_100k"
        idx = len(ex.time_points[level]) - 5  # many countries no longer report
        for scale in ("linear", "log"):
            cb = ex.colorbar_for(metric, level, scale)
            z = np.array(ex.frame_z(metric, level, idx, scale))
            missing = np.isnan(ex.cube[level][metric][idx])
            self.assertGreater(missing.sum(), 0)
            self.assertFalse(np.isnan(z).any())          # every country is drawn
            np.testing.assert_allclose(z[missing], cb["zmin"])
            self.assertTrue((z[~missing] >= 0).all())
            stops = colorscale_for(metric, "default")
            grey_end = max(p for p, colour in stops if colour == "#d9dce1")
            self.assertLess(grey_end, (0 - cb["zmin"]) / (cb["zmax"] - cb["zmin"]))

    def test_colour_scales_run_from_light_to_dark(self):
        def brightness(colour):
            if colour.startswith("#"):
                r, g, b = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
            else:
                r, g, b = (float(v) for v in colour[colour.index("(") + 1:-1].split(",")[:3])
            return 0.299 * r + 0.587 * g + 0.114 * b

        for metric in METRICS:
            for mode in ("default", "monochrome"):
                with self.subTest(metric=metric, mode=mode):
                    stops = colorscale_for(metric, mode)
                    self.assertIsInstance(stops, list)  # a name would be interpreted by the browser
                    self.assertGreater(brightness(stops[2][1]), brightness(stops[-1][1]))  # [0], [1]: no data

    def test_matrices_hold_the_table_values(self):
        ex = self.explorer
        for level in LEVELS:
            table = self.ds.time_data[level]
            i = len(ex.time_points[level]) // 2
            frame = table[table["time_str"] == ex.time_points[level][i]]
            swiss = table[table["iso3"] == "CHE"]
            for metric in METRICS:
                with self.subTest(level=level, metric=metric):
                    np.testing.assert_array_equal(ex.cube[level][metric][i], frame[metric].to_numpy(dtype=float))
                    # point n of a timeline curve is slider position n
                    np.testing.assert_array_equal(ex.cube[level][metric][:, ex.column_of["Switzerland"]],
                                                  swiss[metric].to_numpy(dtype=float))

    def test_a_time_step_sends_only_what_changed(self):
        ex = self.explorer

        def changed(patch):
            return {tuple(op["location"]) for op in patch.to_plotly_json()["operations"]}

        _, _, key = ex.map_update(None, "cases_per_100k", None, "default", "month", "linear", 10)
        patch, frame, new_key = ex.map_update(key, "cases_per_100k", None, "default", "month", "linear", 11)
        self.assertEqual((patch, new_key), (None, None))
        self.assertEqual(set(frame), {"z", "customdata", "title"})
        patch, frame, new_key = ex.map_update(key, "cases_per_100k", None, "monochrome", "month", "linear", 11)
        self.assertIn(("data", 0, "colorscale"), changed(patch))
        self.assertIsNone(frame)
        self.assertIsNotNone(new_key)

        _, key = ex.timeline_update(None, "cases_per_100k", "month", 10, "global", None, "linear", True)
        # nothing is sent for the timeline: the browser only moves the cursor, which must be the first shape
        self.assertEqual(ex.timeline_update(key, "cases_per_100k", "month", 11, "global", None, "linear", True), (None, None))
        figure = ex.make_timeline("cases_per_100k", "month", 11, "global", None, "linear", True)
        self.assertEqual(figure.layout.shapes[0].x0, ex.x["month"][11])

        # hotspot curves are rebuilt exactly when the set of countries changes
        key = None
        for i in range(20, 32):
            _, new_key = ex.timeline_update(key, "new_cases_per_100k", "month", i, "top", None, "linear", True)
            names = ex.top_names("new_cases_per_100k", "month", i, True)
            self.assertEqual(new_key is None, key is not None and key[-1] == names)
            key = new_key or key

    def test_focus_centres_on_the_main_landmass(self):
        ex = self.explorer
        view = lambda name: ex.country_view[ex.iso_of[name]]
        for name, lat, lon, zoom in [("Norway", (57, 72), (4, 32), 3), ("France", (41, 52), (-5, 10), 5),
                                     ("United States of America", (28, 48), (-110, -85), 2),
                                     ("Switzerland", (45, 48), (6, 11), 10)]:
            with self.subTest(name):
                v = view(name)
                self.assertTrue(lat[0] < v["lat"] < lat[1] and lon[0] < v["lon"] < lon[1] and v["scale"] > zoom, v)
        self.assertLess(view("Indonesia")["scale"], 5)  # an island state keeps all its main islands in view
        for v in ex.country_view.values():
            self.assertLessEqual(abs(v["lat"]), 90 * (1 - 1 / v["scale"]) + 1e-9)

    def test_play(self):
        from app.callbacks import play_button

        self.assertEqual(play_button(True, 73, 73), (False, 0))     # play at the end starts over
        self.assertEqual(play_button(True, 10, 73), (False, None))  # play in the middle continues
        self.assertEqual(play_button(False, 10, 73), (True, None))  # pause

    def test_website_has_all_sections_and_figures(self):
        from app.main import create_app

        layout = str(create_app().layout)
        for control_id in ("measure", "level", "color-mode", "scale", "basis", "country", "play", "slider"):
            self.assertIn(f"id='{control_id}'", layout)
        for anchor in ("overview", "explore", "story", "regions", "methods"):
            self.assertIn(f"id='{anchor}'", layout)
        for png in sorted(FIGURE_DIR.glob("*.png")):
            self.assertIn(png.name, layout)
        self.assertEqual(len(list(FIGURE_DIR.glob("*.png"))), 8)


if __name__ == "__main__":
    unittest.main()
