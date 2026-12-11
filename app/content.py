"""Texts of the website. Numbers come from findings.json, written together with the figures."""

TITLE = "COVID-19 spread world map"
PURPOSE = (
    "How did COVID-19 spread across the world between January 2020 and February 2026, and how much can reported "
    "numbers tell us about it?"
)
AUDIENCE = (
    "For students and interested readers who want to explore the data themselves. This is a retrospective study "
    "project, not a tool for current health decisions."
)

NAV = [("overview", "Overview"), ("explore", "Explore"), ("story", "Story"), ("regions", "Regions"), ("methods", "Methods")]


def story(f):
    """Each entry: heading (a question), then figures with how to read, finding and limit."""
    return [
        ("How reliable is the data?", [dict(
            file="fig1_reporting", alt="Share of countries reporting new cases per day, falling sharply after 2022",
            read="The line shows the share of countries that reported a new-case value on a given day (7-day mean).",
            finding="Until 2022 about three quarters of countries report on a given day. From late 2023 only a few do.",
            limit="Later low case numbers partly mean that nobody reported, not that nobody was ill.")]),
        ("How did the waves develop over time?", [
            dict(file="fig2_regions", alt="Stacked weekly cases and deaths by WHO region",
                 read="Each coloured band is one WHO region. The total height is the world total of reported counts.",
                 finding="The largest death wave is the winter 2020/21. The largest case waves come later, with far fewer deaths per case.",
                 limit="The spike of December 2022 mostly reflects China ending its zero-COVID policy and reporting accumulated cases."),
            dict(file="fig3_map_snapshots", alt="Six world maps of weekly incidence between 2020 and 2023",
                 read="Six weeks on identical maps with identical classes, so colours can be compared directly.",
                 finding="Spread starts in few places, then becomes global. January 2022 shows the highest incidence.",
                 limit="Grey means no report in that week. It does not mean zero cases."),
        ]),
        ("Which countries peaked when?", [dict(
            file="fig4_peak_matrix", alt="Heat map of weekly incidence per country, sorted by week of peak", wide=True,
            read="One row per country with more than 20 million inhabitants, sorted by the week of its highest incidence. "
                 "Darker means more cases per 100,000 (log scale).",
            finding="Around the turn of 2021/22 a vertical dark block appears: Omicron hit very different countries almost at once.",
            limit="Early low peaks often come with limited testing. White cells are missing reports.")]),
        ("Did the virus spread across land borders?", [
            dict(file="fig5_borders", alt="Observed arrival order compared with shuffled orders, and lag behind neighbours",
                 read="Left: the observed share of countries with an earlier-infected neighbour against 2,000 random orders. "
                      "Right: days between a country's first cases and those of its earliest neighbour.",
                 finding=f"Observed {f['obs']:.0%} against {f['null_mean']:.0%} by chance (p = {f['p_value']:.3f}). "
                         "Borders play a small, only just detectable role in the order of first detection.",
                 limit="First reported cases also measure testing capacity and air travel. The result is fragile: it depends "
                       "on which countries count as neighbours."),
            dict(file="fig6_moran", alt="Moran's I of weekly incidence above the band expected by chance",
                 read="Moran's I measures whether neighbours have similar incidence. The grey band is what chance would produce.",
                 finding=f"The line lies above the band in {f['moran_share']:.0%} of weeks: neighbours experience similar waves.",
                 limit="Similarity does not show that one country infected the other. Shared variants and policies also explain it."),
        ]),
    ]


def regions(f):
    return [
        dict(file="fig7_regions_small_multiples", alt="Six panels of regional waves against member countries", wide=True,
             read="One panel per WHO region on the same logarithmic axes. Grey lines are countries, the coloured line is the region.",
             finding="Regions differ in level by orders of magnitude and countries within a region vary widely.",
             limit="Reported incidence depends strongly on testing intensity."),
        dict(file="fig8_cases_deaths", alt="Scatter plot of reported cases against deaths per 100,000",
             read="Each bubble is a country on 5 May 2023. Area shows population, dashed lines show deaths per reported case.",
             finding="Countries with the same case rate can differ about tenfold in death rate.",
             limit="This ratio mixes testing, reporting and age structure. It is not the lethality of the virus."),
    ]


METHODS = """
### How the numbers are built
- Daily flows are derived from the cumulative WHO series; downward corrections are removed with a running maximum.
- A month or year (in the static figures: a week) without any report is **no data** (grey), never zero.
- The play button advances one month or year per step, and one week per step in the day view.
- Rates are per 100,000 inhabitants (World Bank population, Natural Earth estimates where missing). World rates are population-weighted.
- Hotspot rankings include only countries with at least one million inhabitants unless you switch this off.
- Neighbours are countries whose Natural Earth outlines touch on their main landmass (land borders only). Static figures are fixed views and do not follow the controls above.

### Limitations
- Reported cases depend on testing; reported deaths are more stable but delayed and incomplete.
- Seven territories have no population value and are left out of per-capita values. International vessels are excluded.
- February 2026 is incomplete: the data end on 8 February.
- Vaccination, hospital, testing, variant and excess-mortality data are not included.

### Glossary
- **Incidence:** new cases in a period per 100,000 inhabitants.
- **Cumulative:** everything reported up to that date.
- **Moran's I:** spatial autocorrelation; high values mean neighbours resemble each other.
- **p-value:** probability of a result at least this extreme if the order were random.

### Sources and terms
- COVID-19 data: [WHO COVID-19 dashboard](https://data.who.int/dashboards/covid19/data), data up to 8 February 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with [WHO's additional terms](https://data.who.int/about/data/terms-and-conditions)
- Population: [World Bank, total population (SP.POP.TOTL)](https://data.worldbank.org/indicator/SP.POP.TOTL), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Country outlines: [Natural Earth, Admin 0 countries](https://www.naturalearthdata.com/), public domain

WHO citation: World Health Organization 2023 data.who.int, WHO Coronavirus (COVID-19) dashboard > More resources \\[Dashboard\\]. <https://data.who.int/dashboards/covid19/more-resources>

The data were changed for this project as described above (derived daily flows, aggregation over time, rates per 100,000). WHO does not endorse this project and is not affiliated with it.

### How to cite
Hartmann, M. (2026). *COVID-19 spread world map* \\[interactive dashboard and analysis\\].
"""
