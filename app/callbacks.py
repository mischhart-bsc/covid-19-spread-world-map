"""Wiring between the controls and the Explorer."""
from dash import Input, Output, State, no_update


def register(app, ex):
    @app.callback(Output("slider", "max"), Output("slider", "value"), Output("slider", "marks"), Input("level", "value"))
    def on_level(level):
        return ex.slider_range(level)

    @app.callback(Output("map", "figure"), Input("metric", "value"), Input("country", "value"), Input("color-mode", "value"),
                  Input("level", "value"), Input("scale", "value"), Input("slider", "value"))
    def on_map(metric, country, color_mode, level, scale, idx):
        return ex.map_patch(metric, country, color_mode, level, scale, idx)

    @app.callback(Output("timeline", "figure"), Input("metric", "value"), Input("country", "value"), Input("level", "value"),
                  Input("timeline-mode", "value"), Input("scale", "value"), Input("min-pop", "value"), Input("slider", "value"))
    def on_timeline(metric, country, level, mode, scale, min_pop, idx):
        return ex.make_timeline(metric, level, idx or 0, mode, country, scale, bool(min_pop))

    @app.callback(Output("country", "value"), Input("map", "clickData"), State("country", "value"), prevent_initial_call=True)
    def on_map_click(click, current):
        if not click:
            return no_update
        name = ex.country_of.get(click["points"][0].get("location"))
        return None if name == current else name  # clicking the focused country again clears the focus

    @app.callback(Output("slider", "value", allow_duplicate=True), Input("timeline", "clickData"), State("level", "value"),
                  prevent_initial_call=True)
    def on_timeline_click(click, level):
        if not click:
            return no_update
        ts = click["points"][0].get("customdata")
        return ex.time_points[level].index(ts) if ts in ex.time_points[level] else no_update
