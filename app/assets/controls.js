// Browser-side behaviour of the selectors defined in app/controls.py.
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
  },
});
