"""Page structure: navigation, headline numbers, interactive explorer, story, regions, methods."""
from dash import dcc, html

from covid_map.config import COLOR_MODES, LEVELS, METRICS, MIN_POP_HOTSPOT
from covid_map.style import fmt_big

from . import content


def options(d):
    return [{"label": v["label"], "value": k} for k, v in d.items()]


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
        html.P("Pick a measure, move through time, and click a country for detail. Grey means no report, not zero.",
               className="muted"),
        html.Div([
            control("Metric", dcc.Dropdown(id="metric", options=options(METRICS), value="cases_per_100k", clearable=False)),
            control("Time resolution", dcc.Dropdown(id="level", options=[{"label": l.capitalize(), "value": l} for l in LEVELS],
                                                   value="month", clearable=False)),
            control("Focus country (or click the map)", dcc.Dropdown(id="country", options=ex.countries, placeholder="Select a country")),
            control("Colour vision", dcc.Dropdown(id="color-mode", options=options(COLOR_MODES), value="default", clearable=False)),
            control("Scale", dcc.RadioItems(id="scale", options=[{"label": " Linear", "value": "linear"}, {"label": " Log", "value": "log"}],
                                            value="linear", inline=True, inputStyle={"marginLeft": "10px"})),
        ], className="controls"),
        dcc.Slider(id="slider", min=0, max=last, step=1, value=last, marks=ex.slider_marks("month"),
                   tooltip={"placement": "bottom"}, updatemode="drag"),
        dcc.Graph(id="map", figure=ex.make_map("cases_per_100k", "month", last, None, "default", "linear"),
                  className="map", config={"displaylogo": False, "scrollZoom": False}),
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
        html.Footer("Data: WHO, World Bank, Natural Earth. Cases depend strongly on testing and reporting."),
    ])
