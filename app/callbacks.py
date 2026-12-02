"""Wiring between the controls and the Explorer."""
from dash import Input, Output, State, no_update

from covid_map.config import LEVEL_CORNERS, MEASURE_ARMS, PLAY_STEP, VISION_ARMS, metric_key

from . import controls


def play_button(paused, value, maximum):
    """Click on play/pause -> (paused, new slider value or None). Playing from the end starts over."""
    if not paused:
        return True, None
    return False, 0 if value >= maximum else None


def next_frame(value, maximum, level):
    return min(value + PLAY_STEP[level], maximum)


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

    @app.callback(Output("slider", "max"), Output("slider", "value"), Output("slider", "marks"),
                  Output("ticker", "disabled", allow_duplicate=True), Input("level", "data"), prevent_initial_call=True)
    def on_level(level):
        return *ex.slider_range(level), True

    @app.callback(Output("ticker", "disabled"), Output("slider", "value", allow_duplicate=True), Input("play", "n_clicks"),
                  State("ticker", "disabled"), State("slider", "value"), State("slider", "max"), prevent_initial_call=True)
    def on_play(_, paused, value, maximum):
        paused, start = play_button(paused, value, maximum)
        return paused, no_update if start is None else start

    @app.callback(Output("slider", "value", allow_duplicate=True), Output("ticker", "disabled", allow_duplicate=True),
                  Input("ticker", "n_intervals"), State("slider", "value"), State("slider", "max"), State("level", "data"),
                  prevent_initial_call=True)
    def on_tick(_, value, maximum, level):
        frame = next_frame(value, maximum, level)
        return frame, True if frame >= maximum else no_update

    @app.callback(Output("play", "children"), Input("ticker", "disabled"))
    def on_play_state(paused):
        return "▶ Play" if paused else "❚❚ Pause"

    @app.callback(Output("date-label", "children"), Input("slider", "value"), Input("level", "data"))
    def on_date(idx, level):
        return ex.date_label(level, idx)

    @app.callback(Output("map", "figure"), Input("metric", "data"), Input("country", "value"), Input("color-mode", "data"),
                  Input("level", "data"), Input("scale", "data"), Input("slider", "value"))
    def on_map(metric, country, color_mode, level, scale, idx):
        return ex.map_patch(metric, country, color_mode, level, scale, idx)

    @app.callback(Output("timeline", "figure"), Input("metric", "data"), Input("country", "value"), Input("level", "data"),
                  Input("timeline-mode", "value"), Input("scale", "data"), Input("min-pop", "value"), Input("slider", "value"))
    def on_timeline(metric, country, level, mode, scale, min_pop, idx):
        return ex.make_timeline(metric, level, idx or 0, mode, country, scale, bool(min_pop))

    @app.callback(Output("country", "value"), Input("map", "clickData"), State("country", "value"), prevent_initial_call=True)
    def on_map_click(click, current):
        if not click:
            return no_update
        name = ex.country_of.get(click["points"][0].get("location"))
        return None if name == current else name  # clicking the focused country again clears the focus

    @app.callback(Output("slider", "value", allow_duplicate=True), Input("timeline", "clickData"), State("level", "data"),
                  prevent_initial_call=True)
    def on_timeline_click(click, level):
        if not click:
            return no_update
        ts = click["points"][0].get("customdata")
        return ex.time_points[level].index(ts) if ts in ex.time_points[level] else no_update
