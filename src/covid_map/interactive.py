"""Plotly builders for the interactive part.

Speed matters here, because playback calls these for every frame:
- the panel is complete (every country in every period), so each column is kept as a (time x country) matrix and a
  frame or a country series is a single array slice, without pandas filtering;
- hover texts are formatted only for the frames that are shown (and cached);
- a pure time step sends only the new map values. The browser repaints the existing countries and moves the
  cursor line on the timeline (app/assets/controls.js); neither chart is redrawn;
- "no data" is a colour step of its own below zero, so every country is always drawn, can be repainted and
  has a tooltip.
"""
from functools import lru_cache

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import shapely
from dash import Patch
from plotly.colors import get_colorscale

from .config import (COLOR_MODES, COVID_EVENTS, HOVER_ROWS, INK, LEVELS, METRICS, MIN_POP_HOTSPOT, OCEAN, WEB_FOCUS,
                     WEB_GRID, WEB_HOTSPOTS, WEB_INK, WEB_MUTED, WEB_PANEL)
from .style import fmt_big

CLEAR = "rgba(0,0,0,0)"  # charts sit directly on the grey page
NO_DATA = "#d9dce1"      # same grey as the land
NO_DATA_SHARE = 0.02     # part of the colour scale reserved below zero
HOVER_BOX = dict(bgcolor=WEB_PANEL, bordercolor=WEB_GRID, font=dict(color=WEB_INK))
LOG_TICKS = {"rate": [0, 1, 10, 100, 1000, 10000, 100000], "count": [0, 10, 1e3, 1e5, 1e7]}
DAY_MS = 86_400_000

# Milestones never change, so their lines and labels are built once.
EVENT_LINES = [dict(type="line", xref="x", yref="y domain", x0=d, x1=d, y0=0, y1=1, opacity=0.6,
                    line=dict(width=1, dash="dot", color=WEB_MUTED)) for d, _ in COVID_EVENTS]
EVENT_LABELS = [dict(x=d, y=1, yref="paper", text=label, showarrow=False, textangle=-90, xanchor="right",
                     yanchor="top", font=dict(size=9, color=WEB_MUTED)) for d, label in COVID_EVENTS]


def build_global(df: pd.DataFrame) -> pd.DataFrame:
    """Global series. Rates are population-weighted: sum of counts divided by the population of the *contributing* countries."""
    has_pop = df["population"].gt(0)
    g = df.assign(pop_w=df["population"].where(has_pop)).groupby("time", as_index=False).agg(
        time_str=("time_str", "first"), total_cases=("total_cases", "sum"), total_deaths=("total_deaths", "sum"),
        new_cases=("new_cases", "sum"), new_deaths=("new_deaths", "sum"))
    pop_cases = df.loc[has_pop].groupby("time")["population"].sum().reindex(g["time"]).to_numpy()
    cum = df.loc[has_pop].groupby("time")[["total_cases", "total_deaths"]].sum().reindex(g["time"])
    rep = df.loc[has_pop & df["new_cases"].notna()].groupby("time")["population"].sum().reindex(g["time"]).to_numpy()
    new = df.loc[has_pop & df["new_cases"].notna()].groupby("time")[["new_cases", "new_deaths"]].sum().reindex(g["time"])
    g["cases_per_100k"] = cum["total_cases"].to_numpy() / pop_cases * 1e5
    g["deaths_per_100k"] = cum["total_deaths"].to_numpy() / pop_cases * 1e5
    g["new_cases_per_100k"] = new["new_cases"].to_numpy() / rep * 1e5      # reporting countries only
    g["new_deaths_per_100k"] = new["new_deaths"].to_numpy() / rep * 1e5
    return g


@lru_cache(maxsize=None)
def _stops(name):
    return get_colorscale(name)


def colorscale_for(metric, color_mode):
    """Explicit colour stops, never a name: plotly.js defines some named scales reversed (YlOrRd, Greys),
    so a name sent by a Patch update would not mean the same as in Python."""
    stops = _stops(METRICS[metric]["scale"] if color_mode == "default" else COLOR_MODES[color_mode]["scale"])
    low = stops[0][1]
    # grey block first; the lowest colour starts before zero so that a true zero can never turn grey
    return [[0.0, NO_DATA], [NO_DATA_SHARE / 2, NO_DATA], [NO_DATA_SHARE / 2, low],
            *([NO_DATA_SHARE + position * (1 - NO_DATA_SHARE), colour] for position, colour in stops)]


def transform(values, scale):
    """Log colouring uses log10(1+x); the colour bar is relabelled in original units."""
    return np.log10(1 + np.asarray(values, dtype=float)) if scale == "log" else np.asarray(values, dtype=float)


def map_title(metric, ts, notes=()):
    """Short first line (fits a phone); remarks go into a small second line."""
    title = f"{METRICS[metric]['label']} · {ts}"
    return f"{title}<br><sup>{' · '.join(notes)}</sup>" if notes else title


def main_landmass(geometry, gap=7.0):
    """The largest part of a country together with every part reachable from it in steps of at most `gap` degrees.
    Keeps island states together but leaves out remote territories (French Guiana, Bouvet Island, Hawaii, ...)."""
    parts = np.array(getattr(geometry, "geoms", [geometry]), dtype=object)
    centres = shapely.centroid(parts)
    area = shapely.area(parts) * np.cos(np.radians(shapely.get_y(centres)))  # square degrees shrink towards the poles
    tree = shapely.STRtree(parts)
    keep = {int(np.argmax(area))}
    todo = list(keep)
    while todo:
        for j in tree.query(parts[todo.pop()], predicate="dwithin", distance=gap).tolist():
            if j not in keep:
                keep.add(j)
                todo.append(j)
    return shapely.union_all(parts[sorted(keep)])


def country_view(geometry):
    """Where the map turns to and how far it zooms when a country is in focus."""
    west, south, east, north = main_landmass(geometry).bounds
    width, height = max(east - west, 1e-3), max(north - south, 1e-3)
    scale = float(np.clip(min(300 / width, 150 / height) * 0.6, 1.0, 40.0))
    limit = 90 * (1 - 1 / scale)  # same rule as in controls.js: never push the map off centre
    return {"lon": float((west + east) / 2), "lat": float(np.clip((south + north) / 2, -limit, limit)), "scale": scale}


class Explorer:
    def __init__(self, ds):
        self.end = ds.panel["date"].max()
        columns = sorted({col for _, col, _ in HOVER_ROWS} | set(METRICS) | {"population"})
        self.cube, self.time_points, self.x, self.world_series = {}, {}, {}, {}
        self.iso = None
        for level in LEVELS:
            df = ds.time_data[level]  # sorted by (time, iso3)
            n_time = df["time"].nunique()
            n_country = len(df) // n_time
            iso = df["iso3"].to_numpy()
            if self.iso is None:
                self.iso = iso[:n_country]
                self.names = df["country"].to_numpy()[:n_country]
            if len(df) != n_time * n_country or not (iso.reshape(n_time, n_country) == self.iso).all():
                raise ValueError(f"the {level} table is not a complete time x country panel")
            self.cube[level] = {c: df[c].to_numpy(dtype=float).reshape(n_time, n_country) for c in columns}
            first = df.iloc[::n_country]  # one row per period
            self.time_points[level] = first["time_str"].tolist()
            self.x[level] = self.plot_x(level, first["time"]).dt.strftime("%Y-%m-%d").tolist()
            self.world_series[level] = build_global(df)

        self.column_of = {name: j for j, name in enumerate(self.names)}
        self.countries = sorted(self.names)
        self.iso_of = dict(zip(self.names, self.iso))
        self.country_of = {v: k for k, v in self.iso_of.items()}
        self.hover = lru_cache(maxsize=256)(self._hover)

        # Colour ranges: shared per (level, metric) so that frames stay comparable; upper end = 99th percentile.
        self.color_max = {(lvl, m): float(np.nanpercentile(self.cube[lvl][m], 99)) for lvl in LEVELS for m in METRICS}

        # Map view per country (centre and zoom)
        self.country_view = {iso: country_view(geometry) for iso, geometry in ds.geo.set_index("iso3").geometry.items()}

    # ---- time ---------------------------------------------------------------------------------
    def clamp(self, level, idx):
        return min(idx or 0, len(self.time_points[level]) - 1)

    def plot_x(self, level, times: pd.Series) -> pd.Series:
        """Years are drawn in the middle of the period they cover, so that they line up with the milestones."""
        if level != "year":
            return times
        ends = (times + pd.DateOffset(years=1)).clip(upper=self.end)
        return times + (ends - times) / 2

    def date_label(self, level, idx):
        return self.time_points[level][self.clamp(level, idx)]

    def slider_marks(self, level, max_labels=9):
        pts = self.time_points[level]
        step = max(1, len(pts) // max_labels)
        return {i: {"label": t, "style": {"fontSize": "11px"}} for i, t in enumerate(pts) if i % step == 0}

    def slider_range(self, level):
        n = len(self.time_points[level]) - 1
        return n, n, self.slider_marks(level)

    # ---- map ----------------------------------------------------------------------------------
    def _hover(self, level, idx):
        """[[country, hover text], ...] of one frame."""
        ts = self.time_points[level][idx]
        rows = [(label, self.cube[level][col][idx], fmt) for label, col, fmt in HOVER_ROWS]
        out = []
        for j, name in enumerate(self.names):
            lines = [f"<b>{name}</b>", ts]
            lines += [f"{label}: {'no report' if np.isnan(v[j]) else fmt.format(v[j])}" for label, v, fmt in rows]
            out.append([name, "<br>".join(lines)])
        return out

    def title_for(self, metric, level, ts, scale):
        """Map title; the running month or year is marked as incomplete."""
        notes = [f"data to {self.end:%d %b %Y}"] if level != "day" and ts == self.time_points[level][-1] else []
        if scale == "log":
            notes.append("log colour scale")
        return map_title(metric, ts, notes)

    def colorbar_for(self, metric, level, scale):
        """Colour range (zero sits NO_DATA_SHARE above zmin) and, for the log scale, the tick labels."""
        zmax = self.color_max[(level, metric)]
        ticks = dict(tickvals=None, ticktext=None)
        if scale == "log":
            values = [t for t in LOG_TICKS[METRICS[metric]["kind"]] if t <= zmax * 1.001]
            ticks = dict(tickvals=[float(np.log10(1 + t)) for t in values], ticktext=[fmt_big(t) for t in values])
            zmax = float(np.log10(1 + zmax))
        return dict(zmin=-zmax * NO_DATA_SHARE / (1 - NO_DATA_SHARE), zmax=zmax, **ticks)

    def frame_z(self, metric, level, idx, scale):
        """Colour values of one frame; countries without a report get zmin, the grey step."""
        values = transform(self.cube[level][metric][idx], scale)
        return np.where(np.isnan(values), self.colorbar_for(metric, level, scale)["zmin"], values).tolist()

    def make_map(self, metric, level, idx, country, color_mode, scale):
        idx = self.clamp(level, idx)
        cb = self.colorbar_for(metric, level, scale)
        fig = go.Figure([
            go.Choropleth(
                locations=self.iso, z=self.frame_z(metric, level, idx, scale), locationmode="ISO-3",
                colorscale=colorscale_for(metric, color_mode), zmin=cb["zmin"], zmax=cb["zmax"],
                customdata=self.hover(level, idx), hovertemplate="%{customdata[1]}<extra></extra>",
                marker=dict(line=dict(color="black", width=0.4)),
                # vertical legend right of the map: lowest value at the bottom, rising upwards
                colorbar=dict(title=dict(text=METRICS[metric]["label"], side="right"), tickvals=cb["tickvals"],
                              ticktext=cb["ticktext"], orientation="v", thickness=12, len=0.9, x=1, xanchor="left",
                              xpad=8, y=0.5, yanchor="middle"),
            ),
            # second trace: outline of the focus country (updated by Patch, never rebuilt)
            go.Choropleth(locations=[], z=[], locationmode="ISO-3", showscale=False, hoverinfo="skip",
                          colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                          marker=dict(line=dict(color=INK, width=2.2))),
        ])
        fig.update_layout(
            title=dict(text=self.title_for(metric, level, self.time_points[level][idx], scale), x=0.01, font=dict(size=14)),
            margin=dict(l=0, r=110, t=50, b=10), paper_bgcolor=CLEAR, font=dict(color=WEB_INK),  # r: legend + toolbar
            modebar=dict(orientation="v", bgcolor=CLEAR, color=WEB_MUTED, activecolor=WEB_INK),
            uirevision=str(country or "world"),
            geo=dict(showframe=False, showcoastlines=False, showcountries=True, countrycolor="black", countrywidth=0.4,
                     showocean=True, oceancolor=OCEAN, showland=True, landcolor=NO_DATA,
                     projection_type="natural earth", bgcolor=CLEAR),
        )
        return fig

    def map_frame(self, metric, level, idx, scale):
        """Everything that changes with the time alone; applied by the browser without a redraw."""
        idx = self.clamp(level, idx)
        return dict(z=self.frame_z(metric, level, idx, scale), customdata=self.hover(level, idx),
                    title=self.title_for(metric, level, self.time_points[level][idx], scale))

    def map_patch(self, metric, country, color_mode, level, scale, idx):
        """Changes to the existing map when more than the time changed. The countries themselves never change,
        so `locations` is not sent again."""
        frame = self.map_frame(metric, level, idx, scale)
        cb = self.colorbar_for(metric, level, scale)
        p = Patch()
        t0 = p["data"][0]
        t0["z"], t0["customdata"] = frame["z"], frame["customdata"]
        p["layout"]["title"]["text"] = frame["title"]
        t0["colorscale"] = colorscale_for(metric, color_mode)
        t0["zmin"], t0["zmax"] = cb["zmin"], cb["zmax"]
        t0["colorbar"]["title"]["text"] = METRICS[metric]["label"]
        t0["colorbar"]["tickvals"], t0["colorbar"]["ticktext"] = cb["tickvals"], cb["ticktext"]
        # A new uirevision resets the user's pan/zoom only when the focus country changes; slider moves keep the view.
        p["layout"]["uirevision"] = str(country or "world")
        iso = self.iso_of.get(country)
        if iso in self.country_view:
            v = self.country_view[iso]
            p["data"][1]["locations"], p["data"][1]["z"] = [iso], [1]
            p["layout"]["geo"]["center"] = {"lon": v["lon"], "lat": v["lat"]}
            p["layout"]["geo"]["projection"]["rotation"] = {"lon": v["lon"]}  # turn the world instead of sliding it
            p["layout"]["geo"]["projection"]["scale"] = v["scale"]
        else:
            p["data"][1]["locations"], p["data"][1]["z"] = [], []
            p["layout"]["geo"]["center"] = {"lon": 0, "lat": 0}
            p["layout"]["geo"]["projection"]["rotation"] = {"lon": 0}
            p["layout"]["geo"]["projection"]["scale"] = 1
        return p

    def map_update(self, previous_key, metric, country, color_mode, level, scale, idx):
        """-> (patch, frame, new key): a patch and a key if the view changed, only a frame for a pure time step."""
        key = [metric, country, color_mode, level, scale]
        if key == previous_key:
            return None, self.map_frame(metric, level, idx, scale), None
        return self.map_patch(metric, country, color_mode, level, scale, idx), None, key

    # ---- timeline -----------------------------------------------------------------------------
    def top_names(self, metric, level, idx, min_pop_only):
        """The five countries with the highest value in one period (countries without a report are not ranked)."""
        idx = self.clamp(level, idx)
        values = self.cube[level][metric][idx]
        ok = ~np.isnan(values)
        if min_pop_only:
            ok &= self.cube[level]["population"][idx] >= MIN_POP_HOTSPOT
        candidates = np.flatnonzero(ok)
        return [self.names[j] for j in candidates[np.argsort(-values[candidates], kind="stable")][:5]]

    def _trace(self, level, y, name, color, width):
        """One timeline curve. Point number i belongs to slider position i (used when the curve is clicked)."""
        date_format = {"day": "%Y-%m-%d", "month": "%Y-%m", "year": "%Y"}[level]
        # Daily dates are evenly spaced: start and step replace 2,228 date strings per curve.
        x = dict(x0=self.x[level][0], dx=DAY_MS) if level == "day" else dict(x=self.x[level])
        return go.Scatter(y=y, name=name, mode="lines+markers" if level == "year" else "lines",
                          line=dict(width=width, color=color),
                          hovertemplate="%{x|" + date_format + "}: %{y:,.1f}<extra>" + name + "</extra>", **x)

    def make_timeline(self, metric, level, idx, mode, country, scale, min_pop_only):
        if mode == "global":
            traces = [self._trace(level, self.world_series[level][metric].to_numpy(), "World", WEB_INK, 2.4)]
            title = "World (population-weighted)"
        else:
            traces = [self._trace(level, self.cube[level][metric][:, self.column_of[name]], name, WEB_HOTSPOTS[i], 2.4)
                      for i, name in enumerate(self.top_names(metric, level, idx, min_pop_only))]
            title = "Five hotspot countries" + (f" (≥ {MIN_POP_HOTSPOT // 1_000_000}M inhabitants)" if min_pop_only else "")
        if country is not None:
            traces.append(self._trace(level, self.cube[level][metric][:, self.column_of[country]], country,
                                      WEB_FOCUS, 3.2))

        ax_type = "log" if scale == "log" else "linear"
        at = self.x[level][self.clamp(level, idx)]
        cursor = dict(type="line", xref="x", yref="y domain", x0=at, x1=at, y0=0, y1=1,
                      line=dict(width=2, dash="dash", color=WEB_INK))
        return go.Figure(data=traces, layout=dict(
            title=dict(text=f"{METRICS[metric]['label']}<br><sup>{title}</sup>", x=0.01, font=dict(size=14)),
            shapes=[cursor, *EVENT_LINES], annotations=EVENT_LABELS,  # the cursor must stay first, see controls.js
            height=340, font=dict(color=WEB_INK), hoverlabel=HOVER_BOX,
            modebar=dict(orientation="v", bgcolor=CLEAR, color=WEB_MUTED, activecolor=WEB_INK), margin=dict(l=55, r=30, t=60, b=40), hovermode="x unified",
            paper_bgcolor=CLEAR, plot_bgcolor=CLEAR, legend=dict(orientation="h", y=-0.2, x=0), uirevision="timeline",
            yaxis=dict(type=ax_type, gridcolor=WEB_GRID, zerolinecolor=WEB_GRID, rangemode="tozero" if ax_type == "linear" else "normal"),
            xaxis=dict(type="date", gridcolor=WEB_GRID),
        ))

    def timeline_update(self, previous_key, metric, level, idx, mode, country, scale, min_pop_only):
        """-> (figure, new key), or (None, None) if the curves stay the same and only the time changed."""
        names = None if mode == "global" else self.top_names(metric, level, idx, min_pop_only)
        key = [metric, level, mode, country, scale, bool(min_pop_only), names]
        if key == previous_key:
            return None, None
        return self.make_timeline(metric, level, idx, mode, country, scale, min_pop_only), key
