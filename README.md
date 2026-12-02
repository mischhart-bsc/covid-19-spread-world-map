# COVID-19 Spread World Map

A one-page website with an interactive dashboard and explanatory figures that shows how COVID-19 spread across the world, from January 2020 to February 2026. Explore cases and deaths on a world map, move through time with a slider, and compare countries on a timeline.

<p>
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Dash-008DE4?logo=plotly&logoColor=white" alt="Dash">
  <img src="https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white" alt="Plotly">
  <img src="https://img.shields.io/badge/GeoPandas-139C5A?logo=pandas&logoColor=white" alt="GeoPandas">
  <img src="https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white" alt="Jupyter">
</p>

The page has five sections: **Overview** (purpose and headline numbers), **Explore** (map and timeline), **Story** (figures that answer four questions, each with how to read it, the finding and its limit), **Regions** and **Methods** (limitations, glossary, sources).

The screenshots below show an earlier version of the explorer.

<p align="center">
  <img src="screenshots/01_dashboard_overview.png" width="95%" alt="Dashboard showing cases per 100k on a world map for January 2022, with a global timeline below">
</p>

The screenshot shows the Omicron wave in January 2022: the map is coloured by cumulative cases per 100,000 inhabitants, and the dashed line on the timeline marks the selected month.

## Features

| Control | What it does |
|---|---|
| **Metric** | Cumulative or new cases and deaths per 100k, plus total cases and total deaths. |
| **Time slider** | Move through 74 months (or the weekly and daily data) and watch the world map change. |
| **Time resolution** | Month, week or day. Flows (new cases, new deaths) are the difference between two period ends of the cumulative series, stocks (totals) take the value at the end of the period. |
| **Scale** | Linear (colour range ends at the 99th percentile) or logarithmic, for the map and the timeline. |
| **Timeline** | Shows the population-weighted world curve or the five hotspot countries of the selected moment. Clicking a point on the timeline jumps the slider to that date. |
| **Hotspot filter** | By default only countries with at least one million inhabitants enter the ranking, because micro-states dominate per-100k rankings. |
| **Milestones** | Six key events are marked on the timeline, from the WHO emergency in January 2020 to its end in May 2023. |
| **Focus country** | Select a country in the list or click it on the map. The map zooms to it, outlines it and adds its curve to the timeline. |
| **Colour vision** | Switches the map to palettes for deuteranopia, protanopia, tritanopia or monochrome viewing. |
| **No data** | Periods without a WHO report are shown grey and as "no report" in the tooltip, never as zero. |
| **Hover** | Shows total and new cases, total and new deaths, and the per-100k values for a country. |

### Top five hotspot countries

<p align="center">
  <img src="screenshots/03_top5_timeline.png" width="95%" alt="Timeline of the five countries with the highest cases per 100k at the selected month">
</p>

The five countries with the highest value are recomputed for the selected month. The screenshot was taken before the population filter was added and therefore shows micro-states (Andorra, the Faroe Islands, Gibraltar, San Marino) next to Slovenia. With the default filter, only countries above one million inhabitants are ranked; the filter can be switched off.

### Colour-blind-friendly modes

The same map (cases per 100k, July 2022) in the default scale, in a palette for colour vision deficiency (deuteranopia) and in monochrome:

| Default | Deuteranopia | Monochrome |
|---|---|---|
| <img src="screenshots/02_colour_default.png" alt="Default colour scale"> | <img src="screenshots/02_colour_deuteranopia.png" alt="Deuteranopia colour scale"> | <img src="screenshots/02_colour_monochrome.png" alt="Monochrome colour scale"> |

The colour-vision modes use Cividis (deuteranopia and protanopia), Viridis (tritanopia) and Greys (monochrome), which are designed to stay readable for the respective forms of colour vision deficiency.

## Data

| Dataset | Used for |
|---|---|
| [WHO COVID-19 global daily data](https://data.who.int/dashboards/covid19/data) | New and cumulative cases and deaths per country and day (534,720 rows, 239 country codes, 2020-01-04 to 2026-02-08). |
| [World Bank total population (SP.POP.TOTL)](https://data.worldbank.org/indicator/SP.POP.TOTL) | Population per country and year, to compute cases and deaths per 100,000 inhabitants. |
| [Natural Earth, 1:10m Admin 0 countries](https://www.naturalearthdata.com/) | Country list with ISO codes, used to match the WHO data to the map. |
| `data/country_adj_fullname.json` | Lists of neighbouring countries by name, used for the border analysis (arrival order and Moran's I). |

## Data preparation

- **Audit first:** From late 2023 almost all countries report only weekly or not at all, and the raw file contains negative corrections. The notebook shows this explicitly and derives all flows from the cumulative series, made monotone with a running maximum.
- **ISO codes:** The WHO file uses ISO-2 codes, the map uses ISO-3. The notebook translates them through Natural Earth's repaired `*_EH` code columns, which already fix France and Norway, and adds a few manual entries for Kosovo and overseas territories. Namibia's code "NA" is protected from being read as a missing value.
- **Non-country entries:** International conveyances (for example the Diamond Princess) have no map geometry and are left out.
- **Population:** World Bank values are matched per country and year, with the last known year carried forward. Where the World Bank has no value (for example Taiwan), the Natural Earth estimate is used. Seven territories without any population are excluded from per-100k values.
- **No data is not zero:** A week or month without any WHO report is `NaN`, so non-reporting countries turn grey instead of looking healthy.
- **World curve:** Global per-100k values are population-weighted, not a sum of country rates.
- **Neighbours:** Country names from the adjacency file are matched to ISO-3 codes through Natural Earth names, every unmatched name is reported, and the result is checked against known facts (for example the neighbours of Switzerland).
- **Performance:** The data is aggregated once per time resolution and the map frames and timelines are precomputed, so moving the slider only swaps data instead of redrawing the whole figure.
- **Colour range:** The colour scale of each metric ends at the 99th percentile, so a few extreme values do not wash out the rest of the map.

## Analysis

`notebooks/analysis.ipynb` explains each design decision with an established visualisation principle (Cleveland and McGill, Bertin, Tufte, Brewer, Shneiderman) and tests two questions about spatial spread.

| | |
|---|---|
| <img src="app/assets/figures/fig3_map_snapshots.png" alt="Six map snapshots of weekly incidence"> | <img src="app/assets/figures/fig4_peak_matrix.png" alt="Heat map of weekly incidence per country, sorted by peak week"> |
| **Fig. 3** Small multiples of maps with shared, log-spaced classes. | **Fig. 4** Reordered matrix: countries sorted by peak week. Omicron forms one vertical block. |
| <img src="app/assets/figures/fig6_moran.png" alt="Moran's I over time"> | <img src="app/assets/figures/fig8_cases_deaths.png" alt="Cases versus deaths per 100k"> |
| **Fig. 6** Neighbouring countries have similar incidence (Moran's I far above the random band in 87 % of weeks), although the date of first detection is hardly explained by land borders (p ≈ 0.1). | **Fig. 8** Reported cases and deaths per 100k with population as bubble area; crude fatality ratios mostly reflect testing and reporting. |

## Run it yourself

Python 3.11 or newer, from the repository root:

```bash
pip install -r requirements.txt
python -m app.main
```

Then open <http://127.0.0.1:8049>. Set the environment variable `PORT` to use another port.

```bash
python scripts/build_figures.py          # after data or figure changes: rebuild the static plots
python -m unittest discover -s tests     # data and website checks
jupyter notebook notebooks/analysis.ipynb
```

## Repository structure

```
.
├── src/covid_map/        # data preparation, analysis, static and interactive figures
├── app/                  # website: layout, callbacks, texts, assets (CSS and static plots)
├── scripts/              # build_figures.py
├── notebooks/            # analysis.ipynb, the explained analysis
├── tests/
├── screenshots/          # README images of the explorer
├── data/
├── requirements.txt
└── environment.yml
```

## Credits

Data from the World Health Organization, the World Bank and Natural Earth. Please check the terms of use of each source before reusing the data.
