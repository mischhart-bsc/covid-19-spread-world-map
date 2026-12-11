"""Wiring between the controls and the Explorer."""
from dash import ClientsideFunction, Input, Output, State, no_update

from covid_map.config import LEVEL_CORNERS, MEASURE_ARMS, VISION_ARMS, metric_key

from . import controls


def play_button(paused, value, maximum):
    """Click on play/pause -> (paused, new slider value or None). Playing from the end starts over."""
    if not paused:
        return True, None
    return False, 0 if value >= maximum else None


def register(app, ex):
    controls.register_dial(app, "measure", MEASURE_ARMS)
    controls.register_dial(app, "level", LEVEL_CORNERS)
    controls.register_dial(app, "color-mode", VISION_ARMS, center="default")
    controls.register_switch(app, "basis", "per100k", "total")
    controls.register_switch(app, "scale", "linear", "log")

    @app.callback(Output("metric", "data"), Output("basis-box", "className"),
                  Input("measure", "data"), Input("basis", "data"))
    def on_measure(measure, basis):
        # The per 100k / total switch only applies to cumulative counts.
        return metric_key(measure, basis), "basis-box" if measure.startswith("cum_") else "basis-box is-hidden"

    # "view-level" changes together with the slider range, so map and timeline are computed once, not twice.
    @app.callback(Output("slider", "max"), Output("slider", "value"), Output("slider", "marks"), Output("view-level", "data"),
                  Output("ticker", "disabled", allow_duplicate=True), Input("level", "data"),
                  State("view-level", "data"), State("slider", "value"), prevent_initial_call=True)
    def on_level(level, old_level, idx):
        maximum, _, marks = ex.slider_range(level)
        return maximum, ex.same_date(old_level, idx, level), marks, level, True

    @app.callback(Output("ticker", "disabled"), Output("slider", "value", allow_duplicate=True), Input("play", "n_clicks"),
                  State("ticker", "disabled"), State("slider", "value"), State("slider", "max"), prevent_initial_call=True)
    def on_play(_, paused, value, maximum):
        paused, start = play_button(paused, value, maximum)
        return paused, no_update if start is None else start

    # Per-frame work that needs no data stays in the browser (assets/controls.js): no server round trip.
    app.clientside_callback(
        ClientsideFunction(namespace="controls", function_name="tick"),
        Output("slider", "value", allow_duplicate=True), Output("ticker", "disabled", allow_duplicate=True),
        Input("ticker", "n_intervals"), State("slider", "value"), State("slider", "max"), State("view-level", "data"),
        State("play-steps", "data"), State("time-labels", "data"), prevent_initial_call=True)
    app.clientside_callback(ClientsideFunction(namespace="controls", function_name="keepCentred"),
                            Output("map-centre", "data"), Input("map", "relayoutData"), prevent_initial_call=True)
    # Moving the dashed line is much cheaper than sending and redrawing the timeline.
    app.clientside_callback(
        ClientsideFunction(namespace="controls", function_name="cursor"),
        Output("cursor-at", "data"), Input("slider", "value"), Input("timeline", "figure"),
        State("view-level", "data"), State("time-x", "data"))
    app.clientside_callback(
        ClientsideFunction(namespace="controls", function_name="dateLabel"),
        Output("date-label", "children"), Input("slider", "value"), Input("view-level", "data"), State("time-labels", "data"))

    app.clientside_callback(
        ClientsideFunction(namespace="controls", function_name="hoverInfo"),
        Output("hover-details", "data"), Output("hover-toggle", "children"), Input("hover-toggle", "n_clicks"),
        prevent_initial_call=True)

    @app.callback(Output("play", "children"), Input("ticker", "disabled"))
    def on_play_state(paused):
        return "▶ Play" if paused else "❚❚ Pause"

    @app.callback(Output("map", "figure"), Output("map-frame", "data"), Output("map-key", "data"),
                  Input("metric", "data"), Input("country", "value"), Input("color-mode", "data"),
                  Input("view-level", "data"), Input("scale", "data"), Input("slider", "value"),
                  Input("hover-details", "data"), State("map-key", "data"))
    def on_map(metric, country, color_mode, level, scale, idx, details, previous):
        update = ex.map_update(previous, metric, country, color_mode, level, scale, idx, details)
        return tuple(no_update if part is None else part for part in update)

    app.clientside_callback(ClientsideFunction(namespace="controls", function_name="paint"),
                            Output("painted", "data"), Input("map-frame", "data"), prevent_initial_call=True)

    @app.callback(Output("timeline", "figure"), Output("timeline-key", "data"),
                  Input("metric", "data"), Input("country", "value"), Input("view-level", "data"),
                  Input("timeline-mode", "value"), Input("scale", "data"), Input("min-pop", "value"), Input("slider", "value"),
                  State("timeline-key", "data"))
    def on_timeline(metric, country, level, mode, scale, min_pop, idx, previous):
        figure, key = ex.timeline_update(previous, metric, level, idx, mode, country, scale, bool(min_pop))
        return (no_update, no_update) if key is None else (figure, key)

    @app.callback(Output("country", "value"), Input("map", "clickData"), State("country", "value"), prevent_initial_call=True)
    def on_map_click(click, current):
        if not click:
            return no_update
        name = ex.country_of.get(click["points"][0].get("location"))
        return None if name == current else name  # clicking the focused country again clears the focus

    @app.callback(Output("slider", "value", allow_duplicate=True), Input("timeline", "clickData"), prevent_initial_call=True)
    def on_timeline_click(click):
        # every curve has one point per slider position, in order
        return click["points"][0].get("pointIndex", no_update) if click else no_update
