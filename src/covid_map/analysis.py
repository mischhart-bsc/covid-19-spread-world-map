"""Statistics behind the figures: border diffusion, spatial autocorrelation and headline numbers."""
import numpy as np
import pandas as pd


def full_weeks(ds):
    """Weekly table without the last week, which is incomplete in most countries."""
    wk = ds.time_data["week"]
    return wk[wk["time"] < wk["time"].max()]


def border_arrival(ds, rng):
    """Compare the arrival order of first cases on the border network with random orders."""
    borders, panel = ds.borders, ds.panel
    daily_nodes = sorted(set(borders.a) | set(borders.b))
    first = (panel[panel["total_cases"] >= 10].groupby("iso3")["date"].min())
    nodes = [n for n in daily_nodes if n in first.index]
    idx = {n: i for i, n in enumerate(nodes)}
    edges = np.array([(idx[a], idx[b]) for a, b in zip(borders.a, borders.b) if a in idx and b in idx])
    arrival = first.loc[nodes].astype("datetime64[ns]").astype("int64").to_numpy() / 8.64e13  # days since epoch

    A = np.zeros((len(nodes), len(nodes)), dtype=bool)
    A[edges[:, 0], edges[:, 1]] = A[edges[:, 1], edges[:, 0]] = True
    has_nb = A.any(axis=1)


    def share_with_earlier_neighbour(arr):
        earlier = (A & (arr[None, :] < arr[:, None])).any(axis=1)
        return earlier[has_nb].mean()


    obs = share_with_earlier_neighbour(arrival)
    null = np.array([share_with_earlier_neighbour(rng.permutation(arrival)) for _ in range(2000)])
    p_val = (np.sum(null >= obs) + 1) / (len(null) + 1)
    nb_min = np.where(A, arrival[None, :], np.inf).min(axis=1)
    lag = (arrival - nb_min)[has_nb]  # days between own arrival and the earliest neighbour arrival (>0: neighbour first)
    return dict(obs=obs, null=null, p_value=p_val, lag=lag, nodes=nodes, A=A, has_nb=has_nb)


def morans_i(z, Ab, rng, perms=199):
    """Moran's I with row-standardised binary weights and a permutation envelope (2.5 % / 97.5 %)."""
    W = Ab / Ab.sum(axis=1, keepdims=True)
    n = len(z); zc = z - z.mean(); denom = zc @ zc
    if denom == 0:
        return np.nan, np.nan, np.nan
    obs_i = (zc @ W @ zc) / denom
    zp = zc[np.argsort(rng.random((perms, n)), axis=1).T]    # (n, perms): random reassignment of values
    sim = np.einsum("ij,ij->j", zp, W @ zp) / denom
    return obs_i, *np.percentile(sim, [2.5, 97.5])


def moran_series(ds, arrival, rng):
    """Weekly Moran's I of log incidence with a permutation envelope."""
    panel, nodes, A, has_nb = ds.panel, arrival["nodes"], arrival["A"], arrival["has_nb"]
    wk_full = full_weeks(ds)
    pop_ok = panel.drop_duplicates("iso3").set_index("iso3")["population"].reindex(nodes).gt(0).to_numpy()
    cand = [n for n, k in zip(nodes, has_nb & pop_ok) if k]
    A_c = A[np.ix_(has_nb & pop_ok, has_nb & pop_ok)]
    wide = wk_full.pivot(index="time", columns="iso3", values="new_cases_per_100k").reindex(columns=cand)

    rows, n_used = [], []
    for t, vals in wide.iterrows():
        if t < pd.Timestamp("2020-03-01"):
            continue
        ok = vals.notna().to_numpy()
        Ab = A_c[np.ix_(ok, ok)]
        connected = Ab.any(axis=1)
        if connected.sum() < 20:
            continue
        z = np.log10(1 + vals.to_numpy()[ok][connected].clip(min=0))
        rows.append((t, *morans_i(z, Ab[np.ix_(connected, connected)], rng)))
        n_used.append(connected.sum())
    moran = pd.DataFrame(rows, columns=["time", "I", "lo", "hi"]).set_index("time")
    e_i = -1 / (max(n_used) - 1)
    return dict(moran=moran, expected=e_i, max_used=int(max(n_used)))


def headline_numbers(ds):
    """Four numbers for the top of the website."""
    month = ds.time_data["month"]
    latest = month.sort_values("time").groupby("iso3").last()
    daily = ds.panel
    end = daily["date"].max()
    recent = daily[daily["date"] > end - pd.Timedelta(days=28)].groupby("iso3")["reported"].max()
    return dict(
        cases=float(latest["total_cases"].sum()), deaths=float(latest["total_deaths"].sum()),
        territories=int(daily["iso3"].nunique()), reporting_recently=int(recent.sum()), end=end,
    )
