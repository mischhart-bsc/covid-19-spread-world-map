"""Paths, visual identity and the settings shared by the notebook, the figures and the app."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
FIGURE_DIR = ROOT / "app" / "assets" / "figures"

# Visual identity: one neutral ink scale, one categorical palette (WHO regions, fixed order).
INK, MUTED, GRID, SURFACE = "#1f2328", "#6b7280", "#e5e7eb", "#ffffff"
REGION_LABELS = {
    "AFR": "Africa", "AMR": "Americas", "EMR": "Eastern Mediterranean",
    "EUR": "Europe", "SEAR": "South-East Asia", "WPR": "Western Pacific",
}
REGION_COLORS = {  # validated categorical order: blue, orange, aqua, magenta, violet, green
    "AFR": "#2a78d6", "AMR": "#eb6834", "EMR": "#1baf7a",
    "EUR": "#6250d6", "SEAR": "#e87ba4", "WPR": "#008300",
}
MAP_CMAP = "YlOrRd"
OCEAN = "#aecbe0"  # interactive map: clearly apart from pale values and the grey "no data" land

# The website is dark grey; the static figures and their cards stay on white.
WEB_INK, WEB_MUTED, WEB_GRID, WEB_PANEL = "#eceef1", "#b0b5be", "#464a52", "#363940"
# World / hotspot / focus line colours stepped for the dark surface
WEB_HOTSPOTS = ["#4d9bf0", "#25b88a", "#a99cf5", "#e57fa9", "#3fc13f"]
WEB_FOCUS = "#f08a4b"

# Milestones used as annotations (Shneiderman: context for the viewer).
COVID_EVENTS = [
    ("2020-01-30", "WHO emergency"), ("2020-03-11", "Pandemic declared"),
    ("2020-12-11", "First vaccines"), ("2021-07-01", "Delta wave"),
    ("2021-11-26", "Omicron"), ("2023-05-05", "Emergency ends"),
]

SHORT = {"United Kingdom of Great Britain and Northern Ireland": "United Kingdom", "Iran (Islamic Republic of)": "Iran",
         "Democratic People's Republic of Korea": "North Korea", "United Republic of Tanzania": "Tanzania",
         "Venezuela (Bolivarian Republic of)": "Venezuela", "Russian Federation": "Russia", "Republic of Korea": "South Korea",
         "Democratic Republic of the Congo": "DR Congo", "Türkiye": "Turkey", "Viet Nam": "Vietnam"}

METRICS = {
    "cases_per_100k":      {"label": "Cumulative cases per 100k",  "scale": "Reds",    "kind": "rate"},
    "new_cases_per_100k":  {"label": "New cases per 100k",         "scale": "YlOrRd",  "kind": "rate"},
    "deaths_per_100k":     {"label": "Cumulative deaths per 100k", "scale": "Purples", "kind": "rate"},
    "new_deaths_per_100k": {"label": "New deaths per 100k",        "scale": "BuPu",    "kind": "rate"},
    "total_cases":         {"label": "Total cases",                "scale": "Oranges", "kind": "count"},
    "total_deaths":        {"label": "Total deaths",               "scale": "Greys",   "kind": "count"},
}
COLOR_MODES = {
    "default":      {"label": "Default", "scale": None},
    "deuteranopia": {"label": "Deuteranopia (green weakness)", "scale": "Cividis"},
    "protanopia":   {"label": "Protanopia (red weakness)", "scale": "Cividis"},
    "tritanopia":   {"label": "Tritanopia (blue weakness)", "scale": "Viridis"},
    "monochrome":   {"label": "Monochrome", "scale": "Greys"},
}
MIN_POP_HOTSPOT = 1_000_000
HOVER_ROWS = [("Total cases", "total_cases", "{:,.0f}"), ("New cases", "new_cases", "{:,.0f}"),
              ("Total deaths", "total_deaths", "{:,.0f}"), ("New deaths", "new_deaths", "{:,.0f}"),
              ("Cases per 100k", "cases_per_100k", "{:,.0f}"), ("Deaths per 100k", "deaths_per_100k", "{:,.1f}"),
              ("New cases per 100k", "new_cases_per_100k", "{:,.1f}")]
LEVELS = ["day", "month", "year"]  # selectable in the explorer (the static figures use weeks)

# Explorer selectors. Wheel arms: (position, value, label).
MEASURE_ARMS = [("top", "new_cases", "New cases"), ("left", "cum_cases", "Cumulative cases"),
                ("right", "cum_deaths", "Cumulative deaths"), ("bottom", "new_deaths", "New deaths")]
VISION_ARMS = [("top", "deuteranopia", "Deuteranopia"), ("left", "protanopia", "Protanopia"),
               ("right", "tritanopia", "Tritanopia"), ("bottom", "monochrome", "Monochrome")]
LEVEL_CORNERS = [("top", "day", "Day"), ("left", "month", "Month"), ("right", "year", "Year")]
PLAY_STEP = {"day": 7, "month": 1, "year": 1}  # slider steps per animation frame
_METRIC_OF = {
    ("new_cases", "per100k"): "new_cases_per_100k", ("new_cases", "total"): "new_cases_per_100k",
    ("new_deaths", "per100k"): "new_deaths_per_100k", ("new_deaths", "total"): "new_deaths_per_100k",
    ("cum_cases", "per100k"): "cases_per_100k", ("cum_cases", "total"): "total_cases",
    ("cum_deaths", "per100k"): "deaths_per_100k", ("cum_deaths", "total"): "total_deaths",
}


def metric_key(measure: str, basis: str) -> str:
    """Wheel arm plus 'per100k'/'total' switch -> metric column. New cases and deaths exist per 100k only."""
    return _METRIC_OF[(measure, basis)]
