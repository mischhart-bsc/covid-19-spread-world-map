"""Custom selectors: cross wheel, triangle and two-position switch.

Each selector keeps its value in a dcc.Store with the id of the group, so the other callbacks only read stores.
The parts are real buttons (keyboard and screen-reader friendly); assets/controls.js moves the dot in the browser.
Button ids encode what a click means: "<group>--<position>--<value>".
"""
from dash import Input, Output, State, ClientsideFunction, dcc, html


def _arm(group, pos, value, label, selected):
    return html.Button(html.Span(label), id=f"{group}--{pos}--{value}", className=f"arm arm-{pos}", n_clicks=0,
                       **{"aria-pressed": str(value == selected).lower()})


def _dial(shape, group, title, arms, value, center=None):
    """Common frame of wheel and triangle. `center` is the value chosen by clicking the middle (no label)."""
    position = {v: p for p, v, _ in arms}.get(value, "center")
    parts = [html.Div(className="body", **{"aria-hidden": "true"}), html.Div(className="dot", **{"aria-hidden": "true"})]
    parts += [_arm(group, p, v, label, value) for p, v, label in arms]
    if center:
        parts.append(html.Button(id=f"{group}--center--{center}", className="hub", n_clicks=0, title="Default colours",
                                 **{"aria-label": "Default colours", "aria-pressed": str(value == center).lower()}))
    return html.Div([
        html.Div(title, className="selector-title"),
        html.Div(parts, id=f"{group}-dial", className=f"{shape} at-{position}", role="group", **{"aria-label": title}),
        dcc.Store(id=group, data=value),
    ], className="selector")


def wheel(group, title, arms, value, center=None):
    return _dial("wheel", group, title, arms, value, center)


def triangle(group, title, corners, value):
    return _dial("triangle", group, title, corners, value)


def switch(group, left, right, value, title):
    """Horizontal two-position slider. `left` and `right` are (value, label)."""
    on_right = value == right[0]
    return html.Div([
        html.Button(left[1], id=f"{group}--left--{left[0]}", className="switch-label", n_clicks=0),
        html.Button(html.Span(className="knob"), id=f"{group}--toggle", className="track", n_clicks=0, role="switch",
                    **{"aria-label": title, "aria-checked": str(on_right).lower()}),
        html.Button(right[1], id=f"{group}--right--{right[0]}", className="switch-label", n_clicks=0),
        dcc.Store(id=group, data=value),
    ], id=f"{group}-switch", className=f"switch {'is-right' if on_right else 'is-left'}")


def register_dial(app, group, arms, center=None):
    ids = [f"{group}--{p}--{v}" for p, v, _ in arms] + ([f"{group}--center--{center}"] if center else [])
    app.clientside_callback(
        ClientsideFunction(namespace="controls", function_name="dial"),
        Output(group, "data"), Output(f"{group}-dial", "className"), *[Output(i, "aria-pressed") for i in ids],
        *[Input(i, "n_clicks") for i in ids], State(f"{group}-dial", "className"), prevent_initial_call=True)


def register_switch(app, group, left, right):
    app.clientside_callback(
        ClientsideFunction(namespace="controls", function_name="toggle"),
        Output(group, "data"), Output(f"{group}-switch", "className"), Output(f"{group}--toggle", "aria-checked"),
        Input(f"{group}--left--{left}", "n_clicks"), Input(f"{group}--right--{right}", "n_clicks"),
        Input(f"{group}--toggle", "n_clicks"), State(group, "data"), prevent_initial_call=True)
