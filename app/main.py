"""Entry point of the website.

Run from the repository root:  python -m app.main
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dash import Dash  # noqa: E402

from covid_map import analysis, data  # noqa: E402
from covid_map.config import FIGURE_DIR  # noqa: E402
from covid_map.interactive import Explorer  # noqa: E402

from app import callbacks, content, layout  # noqa: E402


def create_app() -> Dash:
    ds = data.load_dataset()
    ex = Explorer(ds)
    findings_file = FIGURE_DIR / "findings.json"
    if not findings_file.exists():
        raise FileNotFoundError("Static figures are missing. Run: python scripts/build_figures.py")
    findings = json.loads(findings_file.read_text(encoding="utf8"))

    app = Dash(__name__, title=content.TITLE, update_title=None,
               meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"},
                          {"name": "description", "content": content.PURPOSE}])
    app.layout = layout.build_layout(ex, analysis.headline_numbers(ds), findings, app.get_asset_url)
    callbacks.register(app, ex)
    return app


if __name__ == "__main__":
    create_app().run(debug=False, host="127.0.0.1", port=int(os.environ.get("PORT", "8049")))
