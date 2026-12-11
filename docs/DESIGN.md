# Design framework

The principles behind the COVID-19 spread world map, and where each one shows up. Full citations are in [REFERENCES.md](REFERENCES.md).

## 1. Starting point

**Question:** How did COVID-19 spread across the world, and how much can reported data tell us?

**Audience:** students and interested readers without a statistics or epidemiology background, looking back at the pandemic.

| Task | The reader wants to |
|---|---|
| T1 Follow the spread | see where and when cases or deaths rose |
| T2 Find hotspots | see which countries stood out in a given period |
| T3 Inspect one country | follow its course and compare it with the world |

**Why interaction:** about 3.1 million values (countries, days, metrics) do not fit into one picture.

## 2. Structure

Shneiderman (1996): *overview first, zoom and filter, then details-on-demand.*

| Step | Design |
|---|---|
| Overview | Headline numbers and world map |
| Zoom and filter | Rotate and zoom; metric, time step, period and country |
| Details on demand | Hover values and the country curve |

After exploring, fixed figures (Story, Regions) explain, and Methods states how the numbers are built.

## 3. Visual encoding

| Rule | Design | Source |
|---|---|---|
| Compare rates, not counts | Values per 100,000 by default; totals on request | Bertin; Monmonier |
| Use position for precise reading | Curves show how much; the map shows where | Cleveland & McGill |
| Order needs an ordered variable | One sequential colour scale per metric | Bertin; Harrower & Brewer |
| Respect colour vision | Cividis (red and green weakness), Viridis (blue weakness), monochrome | Harrower & Brewer |
| Keep comparisons fair | Same classes in every map of a series | Monmonier |
| Show change side by side | Small multiples | Tufte |
| Spend ink on data | Dark, quiet background | Tufte |

## 4. Honesty about the data

| Rule | Design | Source |
|---|---|---|
| No data is not zero | Countries without a report are grey | Tufte; Cairo |
| Say what the numbers are | "Reported" counts, not all infections | Cairo |
| Do not let extremes hide the rest | Colour scale ends at the 99th percentile | Monmonier |
| Rank comparable countries | Hotspots include countries with at least one million inhabitants (can be switched off) | |
| Credit sources, state changes | Licences, WHO citation and processing notes on the page | CC BY 4.0 |

## 5. Interaction

| Rule | Design | Source |
|---|---|---|
| Controls must be discoverable | Labelled selectors that show the active choice | Norman |
| Answer quickly (0.1 s feels instant, 1 s keeps the flow) | Only changed values are redrawn; slider to map in 0.12–0.21 s | Nielsen |
| Match the control to the choice | Cross for metric and colour vision, triangle for time step, switches for two-way choices | |
| Prevent getting lost | The world map rotates east–west only; no scroll zoom | |

The cross and triangle are unconventional. Whether people understand them is a **hypothesis**, not a proven strength.

## 6. Analysis

- **Do neighbours have similar incidence?** Moran's I on weekly log incidence, against 199 random reshuffles.
- **Did the first detection follow land borders?** Observed arrival order against 2,000 shuffled orders.

Both describe association. Neither shows that the virus spread across a particular border.

## 7. Evaluation and iteration

Think-aloud with 5 participants, about 10 minutes each: tasks T1 to T3, one learnability task and the SUS questionnaire (Brooke). Material is in [study/](study/). Each finding is recorded with its evidence, the change made and the commit.

## 8. Known weaknesses

- Monochrome: the no-data grey looks like a data value.
- Cividis and Viridis run from dark to light, the opposite of the default scales.
- On dark fills, the black borders are hard to see.
- Reporting differs between countries and almost stops from late 2023.
