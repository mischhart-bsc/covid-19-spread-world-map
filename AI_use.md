# AI use

This file declares how I used AI in this project.

## Tool

From 1 December 2026 (commit `edba03c`) to the submission on 18 December 2026, I worked with Claude Code, Anthropic's coding assistant, using the models Claude Sonnet 5.5 and Claude Opus 5.5. It ran on my laptop with access to this repository and my Python environment. It could read and edit files, run code and tests, start the app in a browser and look up web pages.

## What the AI did

| Part | Use of AI |
|---|---|
| Analysis notebook | Revised and extended `notebooks/analysis.ipynb`: data audit, additional figures, explanations based on visualisation theory, and the two spatial tests (arrival order on the border network, Moran's I). Checked which library versions were outdated. |
| Code structure | Moved data preparation, analysis and figures from the notebook into `src/covid_map/` and `scripts/build_figures.py`, and wrote the automated tests in `tests/`. |
| Website | Wrote the Dash app in `app/`, including the controls I designed (cross, triangle, switches, play button), the linked map and timeline, the layout and the dark theme. |
| Performance | Measured response times and rewrote the update logic so that a time step only sends and repaints new values (report, Section 3.4). |
| Data and licences | Read the terms of the WHO, World Bank and Natural Earth data. Found that the neighbour files from the first prototype (Correlates of War) may not be redistributed, and replaced them with neighbours computed from Natural Earth. Added licence links and WHO's citation to the website and README. |
| Documentation | Drafted the README, `docs/DESIGN.md` and `docs/REFERENCES.md`. |
| Pitch slides | Generated `presentation/covid_spread_pitch.pptx` from my instructions, which I then edited myself. |
| Usability study material | Drafted the consent form, task sheets, SUS questionnaire, moderator guide and result sheet in `docs/study/`, and computed the correct answers to the tasks from the data. |
| Report | Drafted the text of `report/covid_spread_report.docx` and `.pdf` from the project's code, data and results, and assembled the tables and figures. |
| Explanations | Explained concepts to me, for example Moran's I, CC BY 4.0 and the principles cited in the report. |

## What I did

- Chose the dataset, the intended users and the three tasks.
- Designed the controls and the look of the dashboard: I sketched the cross-shaped selector and asked for the triangle, the colour-vision cross, the play button, the vertical legend, the dark grey theme, the black borders and the restricted map movement.
- Decided which changes to keep. I rejected or reverted some proposals, for example a change to the country search and the inclusion of an unrelated dataset.
- Chose which literature the project relies on and decided the scope of the pitch and the report.
- Set the time per study session and edited the slides.

## How the results were checked

- The automated tests (`python -m unittest discover -s tests`) check the data preparation and the dashboard logic, for example that yearly totals equal the final cumulative counts and that missing reports are never drawn as zero.
- Every interface change was tried in the browser.
- All numbers in the report and on the slides come from the data or from `app/assets/figures/findings.json`, which `scripts/build_figures.py` writes with a fixed random seed.
- The details of three journal articles (Cleveland & McGill, 1984; Harrower & Brewer, 2003; Shneiderman, 1996) were checked online. The other references come from the AI's knowledge, and the books were not consulted again to check which statement each one supports.

I am responsible for the content of this repository, the report and the pitch.
