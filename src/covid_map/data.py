"""Loading, harmonising and aggregating the WHO, World Bank and Natural Earth data."""
import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import geopandas as gpd

from .config import DATA


def aggregate(df: pd.DataFrame, level: str) -> pd.DataFrame:
    """Aggregate the daily panel to 'day', 'week' (Mon–Sun), 'month' or 'year'."""
    if level == "day":
        key = df["date"]
    elif level == "week":
        key = df["date"].dt.to_period("W-SUN").dt.start_time
    elif level == "month":
        key = df["date"].dt.to_period("M").dt.to_timestamp()
    elif level == "year":
        key = df["date"].dt.to_period("Y").dt.to_timestamp()
    else:
        raise ValueError("level must be 'day', 'week', 'month' or 'year'")

    out = (
        df.assign(time=key)
        .groupby(["iso3", "time"], sort=True)
        .agg(country=("country", "last"), who_region=("who_region", "last"),
             total_cases=("total_cases", "last"), total_deaths=("total_deaths", "last"),
             population=("population", "last"), n_reports=("reported", "sum"))
        .reset_index()
    )
    for stock, flow in [("total_cases", "new_cases"), ("total_deaths", "new_deaths")]:
        out[flow] = out.groupby("iso3")[stock].diff().fillna(out[stock])

    pop = out["population"].where(out["population"] > 0)
    rate_cols = {"total_cases": "cases_per_100k", "total_deaths": "deaths_per_100k",
                 "new_cases": "new_cases_per_100k", "new_deaths": "new_deaths_per_100k"}
    # A period without any WHO report is "no data", not "zero new cases". At day level this would blank out
    # most days after 2023 (weekly reporting), so the rule applies to week, month and year only.
    if level != "day":
        silent = (out["n_reports"] == 0) & (out["total_cases"] > 0)
        out.loc[silent, ["new_cases", "new_deaths"]] = np.nan
    for col, rate in rate_cols.items():
        out[rate] = out[col] / pop * 1e5
    out["time_str"] = out["time"].dt.strftime({"month": "%Y-%m", "year": "%Y"}.get(level, "%Y-%m-%d"))
    return out.sort_values(["time", "iso3"]).reset_index(drop=True)


def load_dataset(verbose: bool = False) -> SimpleNamespace:
    """Run the whole preparation pipeline once and return every table the project needs."""
    log = print if verbose else (lambda *a, **k: None)
    world = gpd.read_file(DATA / "ne_10m_admin_0_countries" / "ne_10m_admin_0_countries.shp")

    # keep_default_na=False: otherwise pandas reads Namibia's ISO code "NA" as a missing value.
    covid = pd.read_csv(
        DATA / "WHO-COVID-19-global-daily-data.csv",
        keep_default_na=False, na_values={"New_cases": [""], "New_deaths": [""]},
        parse_dates=["Date_reported"],
    )
    wb_pop = pd.read_csv(DATA / "API_SP.POP.TOTL_DS2_en_csv_v2_61" / "API_SP.POP.TOTL_DS2_en_csv_v2_61.csv", skiprows=4)

    audit = pd.DataFrame({
        "WHO daily": [covid.shape[0], covid["Country_code"].nunique(), covid["Date_reported"].min().date(), covid["Date_reported"].max().date()],
        "Natural Earth": [len(world), world["ISO_A2_EH"].nunique(), "-", "-"],
        "World Bank": [len(wb_pop), wb_pop["Country Code"].nunique(), "-", "-"],
    }, index=["rows", "distinct codes", "first date", "last date"])

    # ---- reporting audit
    daily_report_share = covid.assign(reported=covid["New_cases"].notna()).groupby("Date_reported")["reported"].mean()
    neg_cases = int((covid["New_cases"] < 0).sum())
    neg_deaths = int((covid["New_deaths"] < 0).sum())

    # ---- country codes
    geo = world[["ISO_A2_EH", "ISO_A3_EH", "ADMIN", "POP_EST", "geometry"]].rename(
        columns={"ISO_A2_EH": "iso2", "ISO_A3_EH": "iso3", "ADMIN": "country_ne", "POP_EST": "pop_ne"})
    geo.loc[geo["iso2"] == "XK", "iso3"] = "XKX"
    geo = geo[(geo["iso2"] != "-99") & (geo["iso3"] != "-99") & (geo["iso3"] != "ATA")]

    # Several polygons share a code (Australia's external territories, Clipperton Island): merge them per country.
    geo = geo.dissolve(by="iso3", aggfunc={"iso2": "first", "country_ne": "first", "pop_ne": "sum"}).reset_index()
    geo["geometry"] = geo.geometry.simplify(0.04, preserve_topology=True)  # light generalisation for fast plotting
    geo = geo.set_crs(4326, allow_override=True)

    iso2_to_iso3 = dict(zip(geo["iso2"], geo["iso3"]))
    TERRITORY_ISO3 = {  # in the WHO data, but without own polygon in the Natural Earth subset
        "BQ": "BES", "GF": "GUF", "GP": "GLP", "MQ": "MTQ", "RE": "REU", "TK": "TKL", "YT": "MYT",
    }
    NOT_A_COUNTRY = {"XF", "XG", "XH", "XI", "XJ", "XL"}  # international conveyances and vessels

    covid = covid.rename(columns={
        "Date_reported": "date", "Country_code": "iso2", "Country": "country", "WHO_region": "who_region",
        "Cumulative_cases": "total_cases", "Cumulative_deaths": "total_deaths",
        "New_cases": "who_new_cases", "New_deaths": "who_new_deaths"})
    # The source file contains a replacement character instead of two accented letters; restore the names.
    covid["country"] = (covid["country"].str.replace(r"^R.union$", "Réunion", regex=True)
                                         .str.replace(r"^Cura.ao$", "Curaçao", regex=True))
    covid["iso3"] = covid["iso2"].map(iso2_to_iso3).fillna(covid["iso2"].map(TERRITORY_ISO3))

    excluded = covid.loc[covid["iso3"].isna(), ["iso2", "country"]].drop_duplicates()
    assert set(excluded["iso2"]) == NOT_A_COUNTRY, "unexpected unmapped WHO codes"
    log(f"Excluded (no territory): {', '.join(excluded['country'])}")
    covid = covid[covid["iso3"].notna()].copy()

    # ---- population
    years = list(range(2020, 2027))
    wb = wb_pop.rename(columns={"Country Code": "iso3"}).set_index("iso3")
    wb = wb[[str(y) for y in years if str(y) in wb.columns]]
    wb.columns = wb.columns.astype(int)
    wb = wb.reindex(columns=years).ffill(axis=1)  # carry the last known year forward
    pop_long = wb.reset_index().melt(id_vars="iso3", var_name="year", value_name="population").dropna()
    pop_long["year"] = pop_long["year"].astype(int)

    covid["year"] = covid["date"].dt.year
    covid = covid.merge(pop_long, on=["iso3", "year"], how="left")
    covid["population_source"] = np.where(covid["population"].notna(), "World Bank", None)

    pop_ne = geo.set_index("iso3")["pop_ne"]
    fallback = covid["population"].isna() & covid["iso3"].map(pop_ne).gt(0)
    covid.loc[fallback, "population"] = covid.loc[fallback, "iso3"].map(pop_ne)
    covid.loc[fallback, "population_source"] = "Natural Earth"

    coverage = (covid.drop_duplicates("iso3").assign(source=lambda d: d["population_source"].fillna("missing"))["source"].value_counts())
    log("Population source per country:\n", coverage.to_string())
    log("Without population (excluded from per-100k and from global rates):",
          ", ".join(covid.loc[covid["population"].isna(), "country"].unique()))

    # ---- monotone daily panel
    covid = covid.sort_values(["iso3", "date"]).reset_index(drop=True)
    for col in ["total_cases", "total_deaths"]:
        raw = covid[col].copy()
        covid[col] = covid.groupby("iso3")[col].cummax()
        log(f"{col}: {int((covid[col] != raw).sum()):,} daily values raised by the monotone correction")

    covid["who_region"] = covid["who_region"].replace({"Other": np.nan})
    region_of = covid.dropna(subset=["who_region"]).drop_duplicates("iso3").set_index("iso3")["who_region"]
    panel = covid[["date", "iso3", "country", "who_region", "total_cases", "total_deaths", "population"]].copy()
    panel["who_region"] = panel["iso3"].map(region_of)
    panel["reported"] = covid["who_new_cases"].notna().astype(int)  # 1 on days with an actual WHO report

    time_data = {lvl: aggregate(panel, lvl) for lvl in ["month", "week", "day", "year"]}
    for lvl, d in time_data.items():
        log(f"{lvl:>5}: {len(d):>7,} rows, {d['time'].nunique():>5,} periods")

    # ---- land borders
    with open(DATA / "country_adj_fullname.json", encoding="utf8") as f:
        adjacency = json.load(f)

    # Name lookup from all Natural Earth name columns; earlier columns win.
    world_ids = world.assign(iso3=world["ISO_A3_EH"].where(world["ISO_A2_EH"] != "XK", "XKX"))
    world_ids = world_ids[world_ids["iso3"].isin(geo["iso3"])]
    NAME_TO_ISO3 = {}
    for col in ["NAME_LONG", "NAME", "ADMIN"]:  # ADMIN is written last and therefore has priority
        NAME_TO_ISO3.update(dict(zip(world_ids[col], world_ids["iso3"])))
    NAME_TO_ISO3.update({  # historical or alternative spellings used in the adjacency file
        "Antigua & Barbuda": "ATG", "Macedonia": "MKD", "St. Lucia": "LCA",
        "St. Vincent and the Grenadines": "VCT", "Swaziland": "SWZ",
    })

    names = set(adjacency) | {n for v in adjacency.values() for n in v}
    unmatched = sorted(n for n in names if n not in NAME_TO_ISO3)
    log("Names without a modern country:", unmatched)

    pairs = {
        tuple(sorted((NAME_TO_ISO3[a], NAME_TO_ISO3[b])))
        for a, nbrs in adjacency.items() for b in nbrs
        if a in NAME_TO_ISO3 and b in NAME_TO_ISO3 and NAME_TO_ISO3[a] != NAME_TO_ISO3[b]
    }
    borders = pd.DataFrame(sorted(pairs), columns=["a", "b"])

    directed = {(NAME_TO_ISO3[a], NAME_TO_ISO3[b]) for a, n in adjacency.items() for b in n
                if a in NAME_TO_ISO3 and b in NAME_TO_ISO3}
    asym = sum((b, a) not in directed for a, b in directed)
    log(f"{len(borders)} land borders between {len(set(borders.a) | set(borders.b))} countries; "
          f"{asym} of {len(directed)} directed entries had no mirror and were symmetrised")

    # Sanity check against well-known facts.
    nb_of = lambda iso: sorted(set(borders.loc[borders.a == iso, "b"]) | set(borders.loc[borders.b == iso, "a"]))
    assert nb_of("CHE") == ["AUT", "DEU", "FRA", "ITA", "LIE"], nb_of("CHE")
    assert "LBR" not in nb_of("LBY") and "NER" in nb_of("LBY")

    return SimpleNamespace(
        audit=audit, geo=geo, panel=panel, region_of=region_of, time_data=time_data, borders=borders,
        daily_report_share=daily_report_share, neg_cases=neg_cases, neg_deaths=neg_deaths,
    )
