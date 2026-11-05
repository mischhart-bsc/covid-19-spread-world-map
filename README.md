# COVID-19 Spread World Map

An interactive dashboard that shows how COVID-19 spread across the world, from January 2020 to February 2026. Explore cases and deaths on a world map, move through time with a slider, and compare countries on a timeline.

<p>
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Dash-008DE4?logo=plotly&logoColor=white" alt="Dash">
  <img src="https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white" alt="Plotly">
  <img src="https://img.shields.io/badge/GeoPandas-139C5A?logo=pandas&logoColor=white" alt="GeoPandas">
  <img src="https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white" alt="Jupyter">
</p>

<p align="center">
  <img src="screenshots/01_dashboard_overview.png" width="95%" alt="Dashboard showing cases per 100k on a world map for January 2022, with a global timeline below">
</p>

The screenshot shows the Omicron wave in January 2022: the map is coloured by cumulative cases per 100,000 inhabitants, and the dashed line on the timeline marks the selected month.

## Features

| Control | What it does |
|---|---|
| **Metric** | Switch between cases per 100k, deaths per 100k, total cases and total deaths. |
| **Time slider** | Move through 74 months (or the weekly and daily data) and watch the world map change. |
| **Time resolution** | Month, week or day. Flows (new cases, new deaths) are summed per period, stocks (totals) take the value at the end of the period. |
| **Timeline** | Shows the global curve or the five hotspot countries of the selected moment. Clicking a point on the timeline jumps the slider to that date. |
| **Milestones** | Seven key events are marked on the timeline, from the virus identification in December 2019 to the end of the WHO emergency in May 2023. |
| **Focus country** | Highlights the curve of one country in the timeline. |
| **Colour vision** | Switches the map to palettes for deuteranopia, protanopia, tritanopia or monochrome viewing. |
| **Hover** | Shows total and new cases, total and new deaths, and the per-100k values for a country. |

### Top five hotspot countries

<p align="center">
  <img src="screenshots/03_top5_timeline.png" width="95%" alt="Timeline of the five countries with the highest cases per 100k at the selected month">
</p>

The five countries with the highest value are recomputed for the selected month. In January 2022, small countries and territories (Andorra, the Faroe Islands, Gibraltar, San Marino and Slovenia) lead the per-100k ranking. Per-100k values favour small populations, so they are best read next to the total counts.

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
| `data/country_adj.json` | Lists of neighbouring countries, prepared in the notebook for border-based analysis. |

## Data preparation

- **ISO codes:** The WHO file uses ISO-2 codes, the map uses ISO-3. The notebook translates them through Natural Earth and adds manual overrides for territories such as France, Norway, Kosovo, Mayotte and French Guiana.
- **Non-country entries:** International conveyances (for example the Diamond Princess) have no map geometry and are left out.
- **Population:** The World Bank values are matched per country and year. Missing years are filled with the last known population.
- **Performance:** The data is aggregated once per time resolution and the map frames and timelines are precomputed, so moving the slider only swaps data instead of redrawing the whole figure.
- **Colour range:** The colour scale of each metric ends at the 99th percentile, so a few extreme values do not wash out the rest of the map.

## Run it yourself

```bash
pip install -r requirements.txt
jupyter notebook script.ipynb
```

Run all cells from the repository root. The last cell starts the dashboard, which you can open at <http://127.0.0.1:8049>.

## Repository structure

```
.
├── script.ipynb          # Data preparation and the Dash application
├── requirements.txt
├── screenshots/          # Images used in this README
└── data/
    ├── WHO-COVID-19-global-daily-data.csv
    ├── API_SP.POP.TOTL_DS2_en_csv_v2_61/   # World Bank population
    ├── ne_10m_admin_0_countries/            # Natural Earth borders
    └── country_adj.json, country_adj_fullname.json
```

## Credits

Data from the World Health Organization, the World Bank and Natural Earth. Please check the terms of use of each source before reusing the data.
