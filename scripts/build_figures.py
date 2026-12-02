"""Export the static figures and the numbers quoted next to them.

Run from the repository root:  python scripts/build_figures.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from covid_map import analysis, data, figures, style  # noqa: E402
from covid_map.config import FIGURE_DIR  # noqa: E402


def main():
    style.apply_style()
    ds = data.load_dataset()
    rng = np.random.default_rng(42)  # same order of use as in the notebook: arrival test, then Moran's I
    arrival = analysis.border_arrival(ds, rng)
    result = analysis.moran_series(ds, arrival, rng)
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    for name, fig in figures.build_all(ds, arrival, result).items():
        fig.savefig(FIGURE_DIR / f"{name}.png", dpi=170, bbox_inches="tight")
        plt.close(fig)
        print("saved", name)
    moran = result["moran"]
    findings = dict(
        obs=float(arrival["obs"]), null_mean=float(arrival["null"].mean()), p_value=float(arrival["p_value"]),
        median_lag=float(np.median(arrival["lag"])), moran_share=float((moran["I"] > moran["hi"]).mean()),
        moran_median=float(moran["I"].median()),
    )
    (FIGURE_DIR / "findings.json").write_text(json.dumps(findings, indent=2) + "\n", encoding="utf8")
    print(findings)


if __name__ == "__main__":
    main()
