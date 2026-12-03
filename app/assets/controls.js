// Browser-side behaviour of the selectors defined in app/controls.py, and of playback.
window.dash_clientside = Object.assign({}, window.dash_clientside, {
  controls: {
    // Wheel and triangle: outputs are [value, className, ...aria-pressed]; the last argument is the old className.
    dial: function (...args) {
      const ctx = window.dash_clientside.callback_context;
      const id = ctx.triggered[0].prop_id.split(".")[0];
      const [, position, value] = id.split("--");
      const shape = args[args.length - 1].split(" ")[0];
      const pressed = ctx.inputs_list.map((input) => String(input.id === id));
      return [value, shape + " at-" + position, ...pressed];
    },

    // Two-position switch: clicking a label selects it, clicking the track flips.
    toggle: function (_left, _right, _track, current) {
      const ctx = window.dash_clientside.callback_context;
      const id = ctx.triggered[0].prop_id.split(".")[0];
      const left = ctx.inputs_list[0].id.split("--")[2];
      const right = ctx.inputs_list[1].id.split("--")[2];
      let value;
      if (id === ctx.inputs_list[0].id) value = left;
      else if (id === ctx.inputs_list[1].id) value = right;
      else value = current === left ? right : left;
      const onRight = value === right;
      return [value, "switch " + (onRight ? "is-right" : "is-left"), String(onRight)];
    },

    // One animation frame: advance the slider and stop at the end. If the map does not show the current date yet
    // (its title ends with it), wait for the next tick, so a slow computer plays slower instead of skipping frames.
    tick: function (_intervals, value, maximum, level, steps, labels) {
      const map = document.querySelector("#map .js-plotly-plot");
      const shown = map && map.layout && map.layout.title.text;
      if (shown && !shown.includes("· " + labels[level][value])) {
        return [window.dash_clientside.no_update, window.dash_clientside.no_update];
      }
      const frame = Math.min(value + steps[level], maximum);
      return [frame, frame >= maximum ? true : window.dash_clientside.no_update];
    },

    // A pure time step: recolour the countries that are already drawn, instead of redrawing the map (which takes
    // several hundred milliseconds). Uses Plotly's own styling step; if a future Plotly version no longer offers it,
    // the slower public Plotly.restyle does the same.
    paint: function (frame) {
      const map = document.querySelector("#map .js-plotly-plot");
      if (!frame || !map || !map.calcdata) return window.dash_clientside.no_update;
      const shapes = map.calcdata[0];
      const trace = shapes && shapes[0] && shapes[0].trace;
      if (trace && trace._module && typeof trace._module.style === "function") {
        trace.z = map.data[0].z = frame.z;                          // colours, and later redraws (resize)
        trace.customdata = map.data[0].customdata = frame.customdata; // tooltips
        shapes.forEach((shape) => { shape.z = frame.z[shape.index]; });
        trace._module.style(map, shapes);
        window.Plotly.relayout(map, { "title.text": frame.title });
      } else {
        window.Plotly.update(map, { z: [frame.z], customdata: [frame.customdata] }, { "title.text": frame.title }, [0]);
      }
      return frame.title;
    },

    // Move the timeline's cursor (its first shape) to the slider position. Only that SVG line is moved: even
    // Plotly.relayout rebuilds enough of the chart to cost over 100 ms.
    cursor: function (index, _figure, level, positions) {
      const timeline = document.querySelector("#timeline .js-plotly-plot");
      if (!timeline || !timeline.layout || !timeline.layout.shapes) return window.dash_clientside.no_update;
      const at = positions[level][Math.min(index || 0, positions[level].length - 1)];
      const line = timeline.querySelector('.shapelayer path[data-index="0"]');
      const axis = timeline._fullLayout && timeline._fullLayout.xaxis;
      if (line && axis && typeof axis.d2p === "function") {
        for (const shape of [timeline.layout.shapes[0], timeline._fullLayout.shapes[0]]) {
          shape.x0 = shape.x1 = at;                                   // for later redraws (zoom, resize)
        }
        const x = axis.d2p(at);
        line.style.display = x >= 0 && x <= axis._length ? "" : "none";  // outside a zoomed range
        line.setAttribute("d", line.getAttribute("d").replace(/([ML])[-\d.]+,/g, "$1" + (axis._offset + x) + ","));
      } else {
        window.Plotly.relayout(timeline, { "shapes[0].x0": at, "shapes[0].x1": at });
      }
      return at;
    },

    dateLabel: function (index, level, labels) {
      const points = labels[level];
      return points[Math.min(index || 0, points.length - 1)];
    },
  },
});
