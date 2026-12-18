# COVID-19 Spread World Map

A one-page website with an interactive dashboard and explanatory figures that shows how COVID-19 spread across the world, from January 2020 to February 2026. Explore cases and deaths on a world map, play through time or move a slider, and compare countries on a timeline.

<p>
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Dash-008DE4?logo=plotly&logoColor=white" alt="Dash">
  <img src="https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white" alt="Plotly">
  <img src="https://img.shields.io/badge/GeoPandas-139C5A?logo=pandas&logoColor=white" alt="GeoPandas">
  <img src="https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white" alt="Jupyter">
</p>

The page has five sections: **Overview** (purpose and headline numbers), **Explore** (map and timeline), **Story** (figures that answer four questions, each with how to read it, the finding and its limit), **Regions** and **Methods** (limitations, glossary, sources).

<p align="center">
  <img src="screenshots/explorer.jpg" width="85%" alt="Explorer with a cross-shaped metric selector, a triangle for the time resolution, a cross for colour vision, a play button and a world map of cumulative cases per 100k">
</p>

## Controls

The page uses a dark grey theme; the cards with the static figures stay white. On the map, countries have black borders on a blue ocean, and the colour legend stands to the right, with zero at the bottom.

| Control | Shape | What it does |
|---|---|---|
| **Metric** | Cross with four arms | New cases, new deaths, cumulative cases or cumulative deaths. The dot and the colour show the selection. |
| **per 100k / total** | Two-position slider under the cross | Appears for the two cumulative measures. New cases and deaths are always per 100,000 inhabitants. Together this gives six metrics. |
| **Time resolution** | Triangle | Day, month or year. Flows (new cases, new deaths) are the difference between two period ends of the cumulative series, totals take the value at the end of the period. |
| **Colour vision** | Cross with a centre | Deuteranopia, protanopia, tritanopia or monochrome palettes. The centre (the starting position) is the default palette. |
| **Focus country** | Dropdown | Select a country here or click it on the map. The world turns to its main landmass (remote territories such as French Guiana are ignored), zooms in, outlines it and adds its curve to the timeline. |
| **Scale** | Two-position slider | Linear (default, colour range ends at the 99th percentile) or logarithmic, for the map and the timeline. |
| **Play** | Button next to the time slider | Steps through time: one month or year per step, one week per step in the day view. Playing from the last date starts at the beginning. |
| **Timeline** | Dropdown and checkbox | Population-weighted world curve or the five hotspot countries of the selected moment. Clicking a point jumps to that date. By default only countries with at least one million inhabitants are ranked. |

The selectors are real buttons, so they can be used with the keyboard. On narrow screens they stack vertically.

- **Moving the map:** drag sideways to turn the world, and use + and − to zoom. Dragging never slides the map up or down; to look at a far northern or southern country, select it as focus country. The reset button restores the starting view.
- **No data** is grey (also the small block below zero in the legend) and shown as "no report" in the tooltip, never as zero.
- The running month and year are marked as incomplete (the data end on 8 February 2026).
- Hovering a country shows total and new cases, total and new deaths, and the per-100k values.
- Six milestones are marked on the timeline, from the WHO emergency in January 2020 to its end in May 2023.
- Colour vision: Cividis (deuteranopia and protanopia share it), Viridis (tritanopia) and greys (monochrome). The static figures are fixed images and do not follow this selector.

<p align="center">
  <img src="screenshots/new_cases_hotspots.jpg" width="85%" alt="New cases per 100k in January 2022 on the map, with the timeline of the five hotspot countries">
</p>

New cases per 100,000 in January 2022, with the five hotspot countries of that month on the timeline.

## Data

| File in `data/` | Source | Used for | Terms |
|---|---|---|---|
| `WHO-COVID-19-global-daily-data.csv` | World Health Organization, [WHO COVID-19 dashboard data](https://data.who.int/dashboards/covid19/data) | New and cumulative cases and deaths per country and day (534,720 rows, 2020-01-04 to 2026-02-08). | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with [WHO's additional terms](https://data.who.int/about/data/terms-and-conditions) |
| `API_SP.POP.TOTL_DS2_en_csv_v2_61/` | World Bank, World Development Indicators, [total population (SP.POP.TOTL)](https://data.worldbank.org/indicator/SP.POP.TOTL), last updated 2026-02-24 | Population per country and year, for values per 100,000 inhabitants. | [CC BY 4.0](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets) (the World Bank's default) |
| `ne_10m_admin_0_countries/` | [Natural Earth](https://www.naturalearthdata.com/), 1:10m Admin 0 countries, version 5.1.1 | Country codes and outlines. | [Public domain](https://www.naturalearthdata.com/about/terms-of-use/) |

The neighbouring countries used in the border analysis are not a separate dataset: they are calculated from the Natural Earth outlines.

**Not included:** the repository holds no data on vaccinations, testing, hospitalisations or variants. The project therefore cannot say how these relate to cases and deaths.

## Data preparation

- **Audit first:** From late 2023 almost all countries report only weekly or not at all, and the raw file contains negative corrections. The notebook shows this explicitly and derives all flows from the cumulative series, made monotone with a running maximum.
- **ISO codes:** The WHO file uses ISO-2 codes, the map uses ISO-3. `src/covid_map/data.py` translates them through Natural Earth's repaired `*_EH` code columns, which already fix France and Norway, and adds a few manual entries for Kosovo and overseas territories. Namibia's code "NA" is protected from being read as a missing value.
- **Non-country entries:** International conveyances (for example the Diamond Princess) have no map geometry and are left out.
- **Population:** World Bank values are matched per country and year, with the last known year carried forward. Where the World Bank has no value (for example Taiwan), the Natural Earth estimate is used. Seven territories without any population are excluded from per-100k values.
- **No data is not zero:** A week, month or year without any WHO report is `NaN`, so non-reporting countries turn grey instead of looking healthy.
- **World curve:** Global per-100k values are population-weighted, not a sum of country rates.
- **Neighbours:** Two countries are neighbours if their Natural Earth outlines touch on their main landmass (318 land borders). Remote territories are left out, Somaliland counts as Somalia, and the result is checked against known facts (for example the neighbours of Switzerland).
- **Performance:** The data is aggregated once per time resolution and kept as time-by-country matrices, so a frame or a country curve is a single array slice. Hover texts are formatted only for the frames shown. A time step sends only new map values: the browser repaints the countries and moves the timeline cursor without redrawing either chart, and the curves are rebuilt only when they change. Playback advances every half second and waits if the map is not drawn yet.
- **Colour range:** The colour scale of each metric ends at the 99th percentile, so a few extreme values do not wash out the rest of the map.

## Analysis

`notebooks/analysis.ipynb` explains each design decision with an established visualisation principle (Cleveland and McGill, Bertin, Tufte, Brewer, Shneiderman) and tests two questions about spatial spread.

| | |
|---|---|
| <img src="app/assets/figures/fig3_map_snapshots.png" alt="Six map snapshots of weekly incidence"> | <img src="app/assets/figures/fig4_peak_matrix.png" alt="Heat map of weekly incidence per country, sorted by peak week"> |
| **Fig. 3** Small multiples of maps with shared, log-spaced classes. | **Fig. 4** Reordered matrix: countries sorted by peak week. Omicron forms one vertical block. |
| <img src="app/assets/figures/fig6_moran.png" alt="Moran's I over time"> | <img src="app/assets/figures/fig8_cases_deaths.png" alt="Cases versus deaths per 100k"> |
| **Fig. 6** Neighbouring countries have similar incidence (Moran's I above the random band in 89 % of weeks). The date of first detection depends only weakly on land borders (79 % against 74 % by chance, p = 0.035). | **Fig. 8** Reported cases and deaths per 100k with population as bubble area; crude fatality ratios mostly reflect testing and reporting. |

## Run it yourself

Python 3.11 or newer, from the repository root:

```bash
pip install -r requirements.txt
python -m app.main
```

Then open <http://127.0.0.1:8049> (the start takes a moment, because the data is prepared first). Set the environment variable `PORT` to use another port.

With conda, create and activate the environment instead of using pip:

```bash
conda env create -f environment.yml
conda activate ivi_env
```

```bash
python scripts/build_figures.py          # after data or figure changes: rebuild the static plots
python -m unittest discover -s tests     # data and website checks
jupyter notebook notebooks/analysis.ipynb
```

## Repository structure

```
.
├── src/covid_map/        # data preparation, country geometry, analysis, static and interactive figures
├── app/                  # website: layout, callbacks, texts, assets (CSS and static plots)
├── scripts/              # build_figures.py
├── notebooks/            # analysis.ipynb, the explained analysis
├── tests/
├── screenshots/          # README images of the explorer
├── docs/                 # references and usability study material
├── presentation/         # pitch slides
├── report/               # project report (docx and pdf)
├── data/
├── AI_use.md             # declaration of AI use
├── requirements.txt
└── environment.yml
```

## Credits

- COVID-19 data: World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19) dashboard > More resources [Dashboard]. <https://data.who.int/dashboards/covid19/more-resources>. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with [WHO's additional terms](https://data.who.int/about/data/terms-and-conditions).
- Population: The World Bank, World Development Indicators ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
- Map: Made with Natural Earth.

The WHO and World Bank data were changed for this project (see [Data preparation](#data-preparation)). WHO does not endorse this project and is not affiliated with it.

See the [data table](#data) for the terms of each source, [docs/DESIGN.md](docs/DESIGN.md) for the design framework, and [docs/REFERENCES.md](docs/REFERENCES.md) for the literature behind it. These terms cover the data only; the repository has no licence file for the code yet.
