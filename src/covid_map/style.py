"""Matplotlib style and small helpers."""
import matplotlib as mpl
import pandas as pd

from .config import COVID_EVENTS, GRID, INK, MUTED, SURFACE


def apply_style():
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 200, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
        "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "legend.frameon": False, "figure.constrained_layout.use": True,
    })


def mark_events(ax, labels=True, y=1.0):
    """Thin dotted vertical lines for milestones; labels sit above the axes."""
    for date, name in COVID_EVENTS:
        ax.axvline(pd.Timestamp(date), color=MUTED, lw=0.7, ls=":", zorder=0)
        if labels:
            ax.text(pd.Timestamp(date), y, " " + name, transform=ax.get_xaxis_transform(),
                    rotation=90, va="top", ha="right", fontsize=7, color=MUTED)


def fmt_big(x, _=None):
    """1_500_000 -> 1.5M, for axis ticks."""
    for lim, s in [(1e9, "B"), (1e6, "M"), (1e3, "k")]:
        if abs(x) >= lim:
            return f"{x / lim:g}{s}"
    return f"{x:g}"
