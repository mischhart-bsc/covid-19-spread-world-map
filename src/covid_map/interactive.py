"""Plotly builders for the interactive part. All tables are computed once in Explorer.__init__."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Patch
from plotly.colors import get_colorscale

from .config import (COLOR_MODES, COVID_EVENTS, HOVER_ROWS, INK, LEVELS, METRICS, MIN_POP_HOTSPOT, MUTED,
                     REGION_COLORS)
from .style import fmt_big

EVENTS_ISO = [(pd.Timestamp(d), n) for d, n in COVID_EVENTS]
CLEAR = "rgba(0,0,0,0)"  # charts sit directly on the grey page
PAGE_GRID = "#d0d3d8"
LOG_TICKS = {"rate": [0, 1, 10, 100, 1000, 10000, 100000], "count": [0, 10, 1e3, 1e5, 1e7]}


def make_hover(df: pd.DataFrame) -> pd.Series:
    text = "<b>" + df["country"].astype(str) + "</b><br>" + df["time_str"].astype(str)
    for label, col, fmt in HOVER_ROWS:
        text = text + f"<br>{label}: " + df[col].map(lambda v, f=fmt: "no report" if pd.isna(v) else f.format(v))
    return text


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


def colorscale_for(metric, color_mode):
    """Explicit colour stops, never a name: plotly.js defines some named scales reversed (YlOrRd, Greys),
    so a name sent by a Patch update would not mean the same as in Python."""
    name = METRICS[metric]["scale"] if color_mode == "default" else COLOR_MODES[color_mode]["scale"]
    return get_colorscale(name)


def transform(values, scale):
    """Log colouring uses log10(1+x); the colour bar is relabelled in original units."""
    return np.log10(1 + np.asarray(values, dtype=float)) if scale == "log" else np.asarray(values, dtype=float)


def map_title(metric, ts, notes=()):
    """Short first line (fits a phone); remarks go into a small second line."""
    title = f"{METRICS[metric]['label']} · {ts}"
    return f"{title}<br><sup>{' · '.join(notes)}</sup>" if notes else title


class Explorer:
    def __init__(self, ds):
        self.end = ds.panel["date"].max()
        self.time_data = {lvl: ds.time_data[lvl].copy() for lvl in LEVELS}
        for lvl in LEVELS:
            self.time_data[lvl]["hover_text"] = make_hover(self.time_data[lvl])

        self.time_points = {lvl: sorted(self.time_data[lvl]["time_str"].unique()) for lvl in LEVELS}
        self.time_of = {lvl: dict(zip(self.time_data[lvl]["time_str"], self.time_data[lvl]["time"])) for lvl in LEVELS}
        self.map_frames = {(lvl, ts): g for lvl in LEVELS for ts, g in self.time_data[lvl].groupby("time_str")}
        self.countries = sorted(self.time_data["month"]["country"].dropna().unique())
        self.iso_of = self.time_data["month"].drop_duplicates("country").set_index("country")["iso3"].to_dict()
        self.country_of = {v: k for k, v in self.iso_of.items()}
        self.world_series = {lvl: build_global(self.time_data[lvl]) for lvl in LEVELS}


        # Colour ranges: shared per (level, metric) so that frames stay comparable; upper end = 99th percentile.
        self.color_max = {(lvl, m): float(np.nanpercentile(self.time_data[lvl][m], 99)) for lvl in LEVELS for m in METRICS}

        # Map view per country (centre and zoom derived from the bounding box)
        bounds = ds.geo.set_index("iso3").geometry.bounds
        self.country_view = {}
        for iso, r in bounds.iterrows():
            w, h = max(r.maxx - r.minx, 1e-3), max(r.maxy - r.miny, 1e-3)
            self.country_view[iso] = {"lon": float((r.minx + r.maxx) / 2), "lat": float((r.miny + r.maxy) / 2),
                                 "scale": float(np.clip(min(300 / w, 150 / h) * 0.6, 1.0, 40.0))}

    def title_for(self, metric, level, ts, scale):
        """Map title; the running month or year is marked as incomplete."""
        notes = [f"data to {self.end:%d %b %Y}"] if level != "day" and ts == self.time_points[level][-1] else []
        if scale == "log":
            notes.append("log colour scale")
        return map_title(metric, ts, notes)

    def plot_x(self, level, times: pd.Series) -> pd.Series:
        """Years are drawn in the middle of the period they cover, so that they line up with the milestones."""
        if level != "year":
            return times
        ends = (times + pd.DateOffset(years=1)).clip(upper=self.end)
        return times + (ends - times) / 2

    def date_label(self, level, idx):
        return self.time_points[level][min(idx or 0, len(self.time_points[level]) - 1)]

    def colorbar_for(self, metric, level, scale):
        zmax = self.color_max[(level, metric)]
        if scale == "log":
            ticks = [t for t in LOG_TICKS[METRICS[metric]["kind"]] if t <= zmax * 1.001]
            return dict(zmin=0, zmax=float(np.log10(1 + zmax)),
                        tickvals=[float(np.log10(1 + t)) for t in ticks], ticktext=[fmt_big(t) for t in ticks])
        return dict(zmin=0, zmax=zmax, tickvals=None, ticktext=None)

    def slider_marks(self, level, max_labels=9):
        pts = self.time_points[level]
        step = max(1, len(pts) // max_labels)
        return {i: {"label": t, "style": {"fontSize": "11px"}} for i, t in enumerate(pts) if i % step == 0}

    def make_map(self, metric, level, idx, country, color_mode, scale):
        ts = self.time_points[level][min(idx, len(self.time_points[level]) - 1)]
        df = self.map_frames[(level, ts)]
        cb = self.colorbar_for(metric, level, scale)
        fig = go.Figure([
            go.Choropleth(
                locations=df["iso3"], z=transform(df[metric], scale), locationmode="ISO-3",
                colorscale=colorscale_for(metric, color_mode), zmin=cb["zmin"], zmax=cb["zmax"],
                customdata=df[["country", "hover_text"]].to_numpy(), hovertemplate="%{customdata[1]}<extra></extra>",
                marker=dict(line=dict(color="white", width=0.3)),
                colorbar=dict(title=dict(text=METRICS[metric]["label"], side="top"), tickvals=cb["tickvals"],
                              ticktext=cb["ticktext"], orientation="h", thickness=10, len=0.8, x=0.5, y=0, yanchor="top"),
            ),
            # second trace: outline of the focus country (updated by Patch, never rebuilt)
            go.Choropleth(locations=[], z=[], locationmode="ISO-3", showscale=False, hoverinfo="skip",
                          colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                          marker=dict(line=dict(color=INK, width=2.2))),
        ])
        fig.update_layout(
            title=dict(text=self.title_for(metric, level, ts, scale), x=0.01, font=dict(size=14)),
            margin=dict(l=0, r=0, t=50, b=70), paper_bgcolor=CLEAR, modebar=dict(orientation="v"), uirevision=str(country or "world"),
            geo=dict(showframe=False, showcoastlines=False, showcountries=True, countrycolor="white",
                     showocean=True, oceancolor="#eaf2f8", showland=True, landcolor="#d9dce1",
                     projection_type="natural earth", bgcolor=CLEAR),
        )
        return fig


    def timeline_data(self, metric, level, mode, selected_ts, min_pop_only):
        """Return a long frame (name, time, value) and the line names for the requested timeline."""
        if mode == "global":
            g = self.world_series[level][["time", "time_str", metric]].rename(columns={metric: "value"})
            return g.assign(name="World"), ["World"]
        df = self.map_frames[(level, selected_ts)]
        if min_pop_only:
            df = df[df["population"] >= MIN_POP_HOTSPOT]
        top = df.sort_values(metric, ascending=False).head(5)["country"].tolist()
        long = self.time_data[level][self.time_data[level]["country"].isin(top)][["country", "time", "time_str", metric]]
        return long.rename(columns={"country": "name", metric: "value"}), top


    def make_timeline(self, metric, level, idx, mode, country, scale, min_pop_only):
        ts = self.time_points[level][min(idx, len(self.time_points[level]) - 1)]
        data, names = self.timeline_data(metric, level, mode, ts, min_pop_only)
        ax_type = "log" if scale == "log" else "linear"
        fig = go.Figure()
        mode_style = "lines+markers" if level == "year" else "lines"
        date_format = {"day": "%Y-%m-%d", "month": "%Y-%m", "year": "%Y"}[level]
        palette = [REGION_COLORS[k] for k in ("AFR", "EMR", "EUR", "SEAR", "WPR")]  # orange is reserved for the focus country
        for i, nm in enumerate(names):
            d = data[data["name"] == nm]
            fig.add_scatter(x=self.plot_x(level, d["time"]), y=d["value"], name=nm, mode=mode_style, customdata=d["time_str"],
                            line=dict(width=2.4, color=INK if mode == "global" else palette[i % len(palette)]),
                            hovertemplate="%{x|" + date_format + "}: %{y:,.1f}<extra>" + nm + "</extra>")
        if country is not None:
            c = self.time_data[level][self.time_data[level]["country"] == country]
            fig.add_scatter(x=self.plot_x(level, c["time"]), y=c[metric], name=country, mode=mode_style, customdata=c["time_str"],
                            line=dict(width=3.2, color=REGION_COLORS["AMR"]),
                            hovertemplate="%{x|" + date_format + "}: %{y:,.1f}<extra>" + country + "</extra>")
        fig.add_vline(x=self.plot_x(level, pd.Series([self.time_of[level][ts]])).iloc[0], line_width=2, line_dash="dash", line_color=INK)
        for d, label in EVENTS_ISO:
            fig.add_vline(x=d, line_width=1, line_dash="dot", line_color=MUTED, opacity=0.6)
            fig.add_annotation(x=d, y=1, yref="paper", text=label, showarrow=False, textangle=-90, xanchor="right",
                               yanchor="top", font=dict(size=9, color=MUTED))
        title = ("World (population-weighted)" if mode == "global"
                 else "Five hotspot countries" + (f" (≥ {MIN_POP_HOTSPOT // 1_000_000}M inhabitants)" if min_pop_only else ""))
        fig.update_layout(
            title=dict(text=f"{METRICS[metric]['label']}<br><sup>{title}</sup>", x=0.01, font=dict(size=14)),
            height=340, modebar=dict(orientation="v"), margin=dict(l=55, r=30, t=60, b=40), hovermode="x unified", paper_bgcolor=CLEAR,
            plot_bgcolor=CLEAR, legend=dict(orientation="h", y=-0.2, x=0), uirevision="timeline",
            yaxis=dict(type=ax_type, gridcolor=PAGE_GRID, title=None, rangemode="tozero" if ax_type == "linear" else "normal"),
            xaxis=dict(gridcolor=PAGE_GRID),
        )
        return fig

    def slider_range(self, level):
        n = len(self.time_points[level]) - 1
        return n, n, self.slider_marks(level)


    def map_patch(self, metric, country, color_mode, level, scale, idx):
        ts = self.time_points[level][min(idx or 0, len(self.time_points[level]) - 1)]
        df = self.map_frames[(level, ts)]
        cb = self.colorbar_for(metric, level, scale)
        p = Patch()
        t0 = p["data"][0]
        t0["locations"] = df["iso3"].tolist()
        t0["z"] = transform(df[metric], scale).tolist()
        t0["customdata"] = df[["country", "hover_text"]].to_numpy().tolist()
        t0["colorscale"] = colorscale_for(metric, color_mode)
        t0["zmin"], t0["zmax"] = cb["zmin"], cb["zmax"]
        t0["colorbar"]["title"]["text"] = METRICS[metric]["label"]
        t0["colorbar"]["tickvals"], t0["colorbar"]["ticktext"] = cb["tickvals"], cb["ticktext"]
        p["layout"]["title"]["text"] = self.title_for(metric, level, ts, scale)
        # A new uirevision resets the user's pan/zoom only when the focus country changes; slider moves keep the view.
        p["layout"]["uirevision"] = str(country or "world")
        iso = self.iso_of.get(country)
        if iso in self.country_view:
            v = self.country_view[iso]
            p["data"][1]["locations"], p["data"][1]["z"] = [iso], [1]
            p["layout"]["geo"]["center"] = {"lon": v["lon"], "lat": v["lat"]}
            p["layout"]["geo"]["projection"]["scale"] = v["scale"]
        else:
            p["data"][1]["locations"], p["data"][1]["z"] = [], []
            p["layout"]["geo"]["center"] = {"lon": 0, "lat": 0}
            p["layout"]["geo"]["projection"]["scale"] = 1
        return p
