"""The eight static, explanatory Matplotlib figures (used by the notebook and the website)."""
import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib import ticker
from matplotlib.colors import BoundaryNorm, ListedColormap, LogNorm

from .analysis import full_weeks
from .config import INK, MAP_CMAP, MUTED, REGION_COLORS, REGION_LABELS, SHORT, SURFACE
from .style import fmt_big, mark_events


def reporting(ds):
    daily_report_share, neg_cases, neg_deaths = ds.daily_report_share, ds.neg_cases, ds.neg_deaths
    fig, ax = plt.subplots(figsize=(9, 2.6))
    ax.fill_between(daily_report_share.index, daily_report_share.rolling(7, center=True, min_periods=1).mean() * 100,
                    color=REGION_COLORS["AFR"], alpha=0.25, lw=0)
    ax.plot(daily_report_share.index, daily_report_share.rolling(7, center=True, min_periods=1).mean() * 100,
            color=REGION_COLORS["AFR"], lw=1.6)
    mark_events(ax)
    ax.set(ylim=(0, 105), ylabel="% of countries with a value", title="Fig. 1  Share of countries reporting new cases per day (7-day mean)")
    ax.text(0.99, 0.62, f"Raw file also contains {neg_cases} negative case and {neg_deaths} negative death corrections",
            transform=ax.transAxes, ha="right", fontsize=7.5, color=MUTED)
    return fig


def regions_over_time(ds):
    wk_full = full_weeks(ds)
    reg = (wk_full.dropna(subset=["who_region"]).groupby(["time", "who_region"])[["new_cases", "new_deaths"]].sum().reset_index())

    fig, axes = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True)
    for ax, col, title in zip(axes, ["new_cases", "new_deaths"], ["Weekly new cases", "Weekly new deaths"]):
        wide = reg.pivot(index="time", columns="who_region", values=col).fillna(0)[list(REGION_COLORS)]
        ax.stackplot(wide.index, wide.T.values, colors=[REGION_COLORS[r] for r in wide.columns],
                     edgecolor=SURFACE, linewidth=0.4)
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(fmt_big))
        ax.set_title(title)
    mark_events(axes[0])
    mark_events(axes[1], labels=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=REGION_COLORS[r]) for r in REGION_COLORS]
    axes[0].legend(handles, [REGION_LABELS[r] for r in REGION_COLORS], ncol=2, loc="upper right", fontsize=7.5)
    fig.suptitle("Fig. 2  Weekly new COVID-19 cases and deaths by WHO region, 2020–2026", x=0.01, ha="left",
                 fontsize=10.5, fontweight="bold")
    return fig


def map_snapshots(ds):
    wk, geo = ds.time_data['week'], ds.geo
    SNAPSHOTS = ["2020-04-06", "2020-11-16", "2021-04-26", "2022-01-17", "2022-07-18", "2023-01-02"]
    BREAKS = [0, 1, 10, 50, 100, 250, 500, 1000, 2500, np.inf]
    labels = ["< 1", "1–10", "10–50", "50–100", "100–250", "250–500", "500–1k", "1k–2.5k", "> 2.5k"]
    cmap = ListedColormap(mpl.colormaps[MAP_CMAP](np.linspace(0.08, 1, len(BREAKS) - 1)))
    norm_bins = BoundaryNorm(BREAKS[:-1] + [1e9], cmap.N)

    world_robin = geo.to_crs("ESRI:54030")  # Robinson projection: compromise projection for world overviews
    fig, axes = plt.subplots(3, 2, figsize=(9.5, 7.4))
    for ax, snap in zip(axes.flat, SNAPSHOTS):
        t = wk.loc[wk["time"] >= pd.Timestamp(snap), "time"].min()
        frame = world_robin.merge(wk[wk["time"] == t][["iso3", "new_cases_per_100k"]], on="iso3", how="left")
        frame.plot(ax=ax, color="#d9dce1", edgecolor="white", linewidth=0.15)  # no data
        d = frame.dropna(subset=["new_cases_per_100k"])
        d.plot(column="new_cases_per_100k", ax=ax, cmap=cmap, norm=norm_bins, edgecolor="white", linewidth=0.15)
        ax.set_title(f"week of {t:%d %b %Y}", fontsize=9)
        ax.set_axis_off()
    sm = mpl.cm.ScalarMappable(norm=norm_bins, cmap=cmap)
    cb = fig.colorbar(sm, ax=axes, orientation="horizontal", fraction=0.035, pad=0.02, aspect=50,
                      ticks=[(a + b) / 2 for a, b in zip(BREAKS[:-1], BREAKS[1:-1] + [1e9])])
    cb.ax.set_xticks([])  # discrete classes are labelled by text instead of positions
    cb.ax.set_xticklabels([])
    for i, lab in enumerate(labels):
        cb.ax.text((i + 0.5) / len(labels), 0.5, lab, ha="center", va="center", fontsize=7,
                   color=INK if i < 6 else "white", transform=cb.ax.transAxes)
    cb.set_label("New cases per 100,000 inhabitants in the week (grey: no data)")
    fig.suptitle("Fig. 3  Spread of reported COVID-19 across the world", x=0.01, ha="left", fontsize=10.5, fontweight="bold")
    return fig


def peak_matrix(ds):
    wk, wk_full, region_of = ds.time_data['week'], full_weeks(ds), ds.region_of
    big = wk_full[wk_full["population"] > 20e6]
    mat = big.pivot(index="iso3", columns="time", values="new_cases_per_100k").clip(lower=0.05)
    smooth = mat.T.rolling(3, center=True, min_periods=1).mean().T  # 3-week smoothing against reporting noise
    order = smooth.idxmax(axis=1).sort_values().index
    smooth = smooth.loc[order]
    SHORT = {"United Kingdom of Great Britain and Northern Ireland": "United Kingdom", "Iran (Islamic Republic of)": "Iran",
             "Democratic People's Republic of Korea": "North Korea", "United Republic of Tanzania": "Tanzania",
             "Venezuela (Bolivarian Republic of)": "Venezuela", "Russian Federation": "Russia", "Republic of Korea": "South Korea",
             "Democratic Republic of the Congo": "DR Congo", "Türkiye": "Turkey", "Viet Nam": "Vietnam"}
    names_of = wk.drop_duplicates("iso3").set_index("iso3")["country"].replace(SHORT)

    fig = plt.figure(figsize=(10, 9.5))
    gs = fig.add_gridspec(1, 3, width_ratios=[0.012, 1, 0.025], wspace=0.01)
    ax_r, ax, ax_c = (fig.add_subplot(g) for g in gs)
    x = mdates.date2num(smooth.columns.to_pydatetime())
    im = ax.pcolormesh(x, np.arange(len(smooth)), smooth.values, cmap=MAP_CMAP, norm=LogNorm(0.1, 3000), shading="nearest")
    ax.set_yticks(np.arange(len(smooth)), [names_of[i] for i in smooth.index], fontsize=6.3)
    ax.xaxis_date(); ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_ylim(len(smooth) - 0.5, -0.5); ax.grid(False); ax.spines[:].set_visible(False); ax.tick_params(length=0)
    ax_r.imshow(np.array([[mpl.colors.to_rgb(REGION_COLORS.get(region_of.get(i), "#999999"))] for i in smooth.index]), aspect="auto")
    ax_r.set_axis_off()
    fig.colorbar(im, cax=ax_c, label="New cases per 100k and week (log scale)")
    ax.set_title("Fig. 4  Weekly incidence in 20M+ countries, sorted by week of peak", loc="left")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in REGION_COLORS.values()]
    ax.legend(handles, [REGION_LABELS[r] for r in REGION_COLORS], ncol=3, fontsize=7, loc="lower center",
              bbox_to_anchor=(0.5, -0.07), title="Region strip", title_fontsize=7)
    return fig


def border_arrival(arrival):
    obs, null, lag = arrival['obs'], arrival['null'], arrival['lag']
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={"width_ratios": [1, 1]})
    step = 100 / arrival['has_nb'].sum()  # shares move in steps of one country: one bin per step
    bins = np.arange(null.min() * 100 - step / 2, max(null.max(), obs) * 100 + step, step)
    ax1.hist(null * 100, bins=bins, color="#c8ccd2")
    ax1.axvline(obs * 100, color=REGION_COLORS["AMR"], lw=2)
    ax1.annotate(f"observed {obs * 100:.0f}%", (obs * 100, ax1.get_ylim()[1] * 0.9), xytext=(-6, 0), textcoords="offset points",
                 ha="right", color=REGION_COLORS["AMR"], fontsize=8)
    ax1.set(xlabel="% of countries with an earlier-infected neighbour", ylabel="shuffled arrival dates (2,000 runs)",
            title="Fig. 5a  Observed vs. random arrival order")
    ax2.hist(np.clip(lag, -100, 200), bins=np.arange(-100, 205, 10), color=REGION_COLORS["AFR"], alpha=0.8)
    ax2.axvline(0, color=INK, lw=0.8)
    ax2.set(xlabel="days: own arrival minus earliest neighbour arrival (clipped)", ylabel="countries",
            title="Fig. 5b  Lag behind the first infected neighbour")
    return fig


def moran(result):
    moran, e_i, n_max = result['moran'], result['expected'], result['max_used']
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.fill_between(moran.index, moran["lo"], moran["hi"], color="#c8ccd2", alpha=0.7, lw=0, label="95 % band under randomness")
    ax.plot(moran.index, moran["I"], color=REGION_COLORS["EUR"], lw=1.8, label="Moran's I (observed)")
    ax.axhline(e_i, color=MUTED, lw=0.8, ls="--")
    mark_events(ax)
    ax.set(ylabel="Moran's I", title=f"Fig. 6  Do neighbouring countries have similar incidence? (up to {n_max} countries)")
    ax.legend(loc="lower right", fontsize=7.5)
    return fig


def regional_multiples(ds):
    wk_full = full_weeks(ds)
    wk_pop = wk_full[(wk_full["population"] > 1e6) & wk_full["who_region"].notna()]
    smooth_c = (wk_pop.pivot(index="time", columns="iso3", values="new_cases_per_100k").clip(lower=0.1)
                .rolling(4, center=True, min_periods=1).mean())
    rep = wk_full.dropna(subset=["who_region", "new_cases_per_100k"])  # countries with a report in the week
    region_sum = rep.groupby(["time", "who_region"])[["new_cases", "population"]].sum()
    region_rate = (region_sum["new_cases"] / region_sum["population"] * 1e5).unstack().rolling(4, center=True, min_periods=1).mean()

    fig, axes = plt.subplots(2, 3, figsize=(10, 5), sharex=True, sharey=True)
    for ax, r in zip(axes.flat, REGION_COLORS):
        members = wk_pop.loc[wk_pop["who_region"] == r, "iso3"].unique()
        ax.plot(smooth_c.index, smooth_c[members], color="#cfd3d9", lw=0.5)
        ax.plot(region_rate.index, region_rate[r].clip(lower=0.1), color=REGION_COLORS[r], lw=2)
        ax.set_title(f"{REGION_LABELS[r]} ({len(members)})", fontsize=9)
        ax.set_yscale("log"); ax.set_ylim(0.1, 5000)
        mark_events(ax, labels=False)
        ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.supylabel("New cases per 100k and week (log)", fontsize=8.5)
    fig.suptitle("Fig. 7  Regional waves (coloured) against their member countries (grey, 1M+ inhabitants)",
                 x=0.01, ha="left", fontsize=10.5, fontweight="bold")
    return fig


def cases_vs_deaths(ds):
    TIME_DATA = ds.time_data
    day = TIME_DATA["day"]
    snap = day[day["time"] == pd.Timestamp("2023-05-05")].dropna(subset=["cases_per_100k", "deaths_per_100k"])
    snap = snap[(snap["cases_per_100k"] > 0) & (snap["deaths_per_100k"] > 0)]

    fig, ax = plt.subplots(figsize=(8.4, 5.4))
    for r, c in REGION_COLORS.items():
        s = snap[snap["who_region"] == r]
        ax.scatter(s["cases_per_100k"], s["deaths_per_100k"], s=s["population"] / 1e6 * 2.2 + 6, color=c,
                   alpha=0.65, edgecolor=SURFACE, linewidth=0.6, label=REGION_LABELS[r])
    xs = np.array([1e2, 1e5])
    for cfr in [0.001, 0.01, 0.1]:
        ax.plot(xs, xs * cfr, color=MUTED, lw=0.7, ls="--")
        x_lab = min(1.1e5, 700 / cfr)  # keep the guide label inside the axes
        ax.text(x_lab, x_lab * cfr * 1.05, f"{cfr * 100:g}% deaths per case", fontsize=7, color=MUTED, ha="right", va="bottom",
                rotation=33, rotation_mode="anchor")
    ax.set(xscale="log", yscale="log", xlim=(1e2, 1.2e5), ylim=(0.3, 1e3),
           xlabel="Reported cases per 100k (log)", ylabel="Reported deaths per 100k (log)",
           title="Fig. 8  Reported cases and deaths per 100k, 5 May 2023 (bubble area = population)")
    for iso in ["USA", "IND", "CHN", "BRA", "PER", "CHE", "JPN", "KOR", "ZAF"]:  # selective direct labels
        row = snap[snap["iso3"] == iso]
        if len(row):
            ax.annotate(SHORT.get(row["country"].iloc[0], row["country"].iloc[0]),
                        (row["cases_per_100k"].iloc[0], row["deaths_per_100k"].iloc[0]),
                        xytext=(5, 5), textcoords="offset points", fontsize=7.5)
    handles = [plt.Line2D([], [], marker="o", ls="", color=c, markersize=6) for c in REGION_COLORS.values()]
    ax.legend(handles, [REGION_LABELS[r] for r in REGION_COLORS], loc="upper left", fontsize=7.5,
              title="WHO region", title_fontsize=7.5)
    return fig


def build_all(ds, arrival, moran_result):
    """Name -> figure, in the order of the figure numbers."""
    return {
        "fig1_reporting": reporting(ds),
        "fig2_regions": regions_over_time(ds),
        "fig3_map_snapshots": map_snapshots(ds),
        "fig4_peak_matrix": peak_matrix(ds),
        "fig5_borders": border_arrival(arrival),
        "fig6_moran": moran(moran_result),
        "fig7_regions_small_multiples": regional_multiples(ds),
        "fig8_cases_deaths": cases_vs_deaths(ds),
    }
