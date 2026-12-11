"""Page structure: navigation, headline numbers, interactive explorer, story, regions, methods."""
from dash import dcc, html

from covid_map.config import LEVEL_CORNERS, MEASURE_ARMS, MIN_POP_HOTSPOT, PLAY_STEP, VISION_ARMS
from covid_map.style import fmt_big

from . import content, controls

PLAY_INTERVAL_MS = 500  # time per playback frame


def control(label, component, cls="control"):
    return html.Div([html.Label(label), component], className=cls)


def section(anchor, title, children):
    return html.Section([html.H2(title), *children], id=anchor)


def tile(value, label):
    return html.Div([html.Div(value, className="tile-value"), html.Div(label, className="tile-label")], className="tile")


def figure_card(item, src):
    """A static plot with its explanation: how to read it, what it shows, what it cannot show."""
    text = html.Div([
        html.P([html.Strong("How to read: "), item["read"]]),
        html.P([html.Strong("Finding: "), item["finding"]]),
        html.P([html.Strong("Limit: "), item["limit"]], className="limit"),
        html.A("Open full size", href=src, target="_blank"),
    ], className="card-text")
    image = html.A(html.Img(src=src, alt=item["alt"]), href=src, target="_blank", className="card-image")
    return html.Article([image, text], className="card wide" if item.get("wide") else "card")


def overview(numbers):
    end = f"{numbers['end']:%d %B %Y}"
    return section("overview", "Overview", [
        html.P(content.PURPOSE, className="lead"),
        html.P(content.AUDIENCE, className="muted"),
        html.Div([
            tile(fmt_big(round(numbers["cases"] / 1e6) * 1e6), "reported cases"),
            tile(f"{numbers['deaths'] / 1e6:.1f}M", "reported deaths"),
            tile(str(numbers["territories"]), "countries and territories"),
            tile(str(numbers["reporting_recently"]), "of them reported cases in the last 28 days"),
        ], className="tiles"),
        html.P(f"WHO data up to {end}. Counts are cumulative reports, not estimates of all infections.", className="muted"),
    ])


def explorer(ex):
    last = len(ex.time_points["month"]) - 1
    return section("explore", "Explore", [
        html.P("Pick a measure, a time step and a country, then press play. Grey means no report, not zero.",
               className="muted"),
        html.Div([
            html.Div([
                controls.wheel("measure", "Metric", MEASURE_ARMS, "cum_cases"),
                html.Div(controls.switch("basis", ("per100k", "per 100k"), ("total", "total"), "per100k",
                                         "Cumulative values: per 100k or total"), id="basis-box", className="basis-box"),
            ]),
            controls.triangle("level", "Time resolution", LEVEL_CORNERS, "month"),
            controls.wheel("color-mode", "Colour vision", VISION_ARMS, "default", center="default"),
        ], className="selectors"),
        dcc.Store(id="metric", data="cases_per_100k"),
        dcc.Store(id="view-level", data="month"),
        dcc.Store(id="map-key"),       # what the map currently shows, apart from the time
        dcc.Store(id="timeline-key"),  # the same for the timeline curves
        dcc.Store(id="time-labels", data=ex.time_points),
        dcc.Store(id="time-x", data=ex.x),  # cursor positions
        dcc.Store(id="cursor-at"),
        dcc.Store(id="map-frame"),  # values of the current time step, painted by the browser
        dcc.Store(id="painted"),
        dcc.Store(id="map-centre"),
        dcc.Store(id="play-steps", data=PLAY_STEP),
        html.Div([
            control("Focus country (or click the map)", dcc.Dropdown(id="country", options=ex.countries, placeholder="Select a country")),
            html.Button("Hover info: on", id="hover-toggle", n_clicks=0, className="hover-toggle",
                        title="Box that follows the mouse over the map: all values, or only the country name"),
            dcc.Store(id="hover-details", data=True),
            html.Div([html.Label("Scale"), controls.switch("scale", ("linear", "Linear"), ("log", "Log"), "linear",
                                                           "Colour and axis scale: linear or logarithmic")],
                     className="scale-box"),
        ], className="controls"),
        html.Div([
            html.Button("▶ Play", id="play", n_clicks=0, className="play"),
            html.Div(dcc.Slider(id="slider", min=0, max=last, step=1, value=last, marks=ex.slider_marks("month"),
                                updatemode="drag", allow_direct_input=False), className="slider-box"),
            html.Div(ex.date_label("month", last), id="date-label", className="date-label"),
        ], className="playbar"),
        dcc.Interval(id="ticker", interval=PLAY_INTERVAL_MS, disabled=True),
        dcc.Graph(id="map", figure=ex.make_map("cases_per_100k", "month", last, None, "default", "linear"),
                  className="map",
                  # no pan or selection tools: the map is only turned and zoomed (see keepCentred in controls.js)
                  config={"displaylogo": False, "scrollZoom": False,
                          "modeBarButtonsToRemove": ["pan2d", "select2d", "lasso2d"]}),
        html.Div([
            control("Timeline", dcc.Dropdown(id="timeline-mode", options=[{"label": "World", "value": "global"},
                                                                         {"label": "Top 5 hotspots", "value": "top"}],
                                             value="global", clearable=False)),
            dcc.Checklist(id="min-pop", value=["on"], options=[
                {"label": f" Hotspots: only countries ≥ {MIN_POP_HOTSPOT // 1_000_000}M inhabitants", "value": "on"}]),
        ], className="controls"),
        dcc.Graph(id="timeline", config={"displaylogo": False}, className="timeline"),
    ])


def build_layout(ex, numbers, findings, asset_url):
    def src(item):
        return asset_url(f"figures/{item['file']}.png")

    story = []
    for question, items in content.story(findings):
        story.append(html.H3(question))
        story.append(html.Div([figure_card(i, src(i)) for i in items], className="cards"))

    return html.Div([
        html.Header([
            html.A(content.TITLE, href="#overview", className="brand"),
            html.Nav([html.A(label, href=f"#{anchor}") for anchor, label in content.NAV]),
        ]),
        html.Main([
            html.H1(content.TITLE),
            overview(numbers),
            explorer(ex),
            section("story", "Story", [
                html.P("Fixed views that explain what the explorer shows. They do not follow the controls above.", className="muted"),
                *story,
            ]),
            section("regions", "Regions", [html.Div([figure_card(i, src(i)) for i in content.regions(findings)], className="cards")]),
            section("methods", "Methods", [dcc.Markdown(content.METHODS, link_target="_blank", className="methods")]),
        ]),
        html.Footer([
            "Data: WHO and World Bank (",
            html.A("CC BY 4.0", href="https://creativecommons.org/licenses/by/4.0/", target="_blank"),
            ", processed for this project), Natural Earth. WHO does not endorse this project. "
            "Cases depend strongly on testing and reporting. ",
            html.A("Sources and terms", href="#methods"),
        ]),
    ])
