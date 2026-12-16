// Workbook definitions are replayable rows. Never mutate the shared gallery data.
(() => {
  "use strict";
  const S = window.SUITE,
    A = window.SUITE_APP,
    R = S.R;
  const options = (id) =>
    R.workbook.find((r) => r.id === id).options.split("|");
  const rule = (id) => R.model.find((r) => r.id === id);
  const check = (ok, message) => {
    if (!ok) throw Error(message);
  };
  const sum = (xs) => xs.reduce((a, b) => a + b, 0);
  const group = (rows, key) => {
    const map = new Map();
    for (const r of rows) {
      const k = key(r);
      if (!map.has(k)) map.set(k, []);
      map.get(k).push(r);
    }
    return map;
  };
  function model(book) {
    check(
      R.datasets.some((d) => d.id === book.ds),
      "Unknown source",
    );
    const fields = new Map(S.fieldsOf(book.ds).map((f) => [f.field, { ...f }]));
    const rows = S.D[book.ds].map((r) => ({ ...r }));
    const field = (k) => {
      check(fields.has(k), "Unknown field " + k);
      return fields.get(k);
    };
    const numeric = (k) =>
      check(field(k).kind === "measure", "Choose a measure for " + k);
    const paths = [],
      conditions = [],
      parameters = [];
    for (const r of book.rules) {
      const { id, fields: keys, name, measure: m, field: k, by: b } = r;
      const spec = rule(id);
      check(spec, "Unknown operation");
      for (const input of spec.inputs.split("|")) {
        check(String(r[input] ?? "").trim(), "Missing " + input);
        if (["field", "by"].includes(input)) field(r[input]);
        if (input === "measure") numeric(m);
        if (input === "fields") keys.forEach(field);
        if (R.workbook.some((o) => o.id === input))
          check(options(input).includes(r[input]), "Invalid " + input);
      }
      if (!spec.kind) {
        switch (id) {
          case "folder":
            keys.forEach((key) => (field(key).folder = name));
            break;
          case "rename":
            field(k).label = name;
            break;
          case "detail":
            field(k).parent = b;
            break;
          case "default":
            check(
              !field(m).grain || r.aggregation === "sum",
              "Fixed totals use sum",
            );
            Object.assign(field(m), { agg: r.aggregation, format: r.format });
            break;
          case "path":
            check(
              keys.length > 1 && keys.every((x) => field(x).kind !== "measure"),
              "Select at least two dimensions",
            );
            paths.push(r);
            break;
          case "alias":
            (field(k).aliases ??= new Map()).set(r.values, name);
            break;
          case "condition":
            conditions.push(r);
            break;
        }
        continue;
      }
      check(
        /^[a-zA-Z_]\w*$/.test(name) && !(name in rows[0]) && !fields.has(name),
        "Use a new field ID with letters, digits and underscores",
      );
      const meta = {
        field: name,
        label: name,
        kind: spec.kind,
        agg: "sum",
        about: spec.label,
        source_field: JSON.stringify(r),
        op: id,
      };
      let compute;
      switch (id) {
        case "set":
        case "group": {
          const members = new Set(r.values.split("|"));
          compute = (row) =>
            members.has(String(row[k]))
              ? id === "set"
                ? "In"
                : name
              : id === "set"
                ? "Out"
                : row[k];
          break;
        }
        case "combine":
          check(
            [k, b].every((x) => ["set", "combine"].includes(field(x).op)),
            "Choose two sets",
          );
          compute = (row) => {
            const x = row[k] === "In",
              y = row[b] === "In";
            return (
              r.operation === "union"
                ? x || y
                : r.operation === "intersection"
                  ? x && y
                  : x && !y
            )
              ? "In"
              : "Out";
          };
          break;
        case "bin":
          check(
            +r.width > 0 && Number.isFinite(+r.width),
            "Use a positive bin width",
          );
          compute = (row) =>
            row[m] == null ? null : Math.floor(row[m] / r.width) * r.width;
          break;
        case "parameter":
          check(Number.isFinite(+r.amount), "Enter a number");
          parameters.push(r);
          compute = () => +r.amount;
          meta.agg = "mean";
          break;
        case "formula": {
          const parts = r.expression
            .trim()
            .match(
              /^([a-zA-Z_]\w*|-?\d+(?:\.\d+)?)\s*([+*/-])\s*([a-zA-Z_]\w*|-?\d+(?:\.\d+)?)$/,
            );
          check(parts, "Expected field or number, operator, field or number");
          const operand = (x) => {
            if (Number.isFinite(+x)) return () => +x;
            numeric(x);
            check(
              !field(x).grain,
              "Fixed totals cannot be repeated in row formulas",
            );
            return (row) => row[x];
          };
          const left = operand(parts[1]),
            right = operand(parts[3]);
          compute = (row) => {
            const a = left(row),
              b = right(row);
            if (a == null || b == null) return null;
            const v = { "+": a + b, "-": a - b, "*": a * b, "/": a / b }[
              parts[2]
            ];
            return Number.isFinite(v) ? v : null;
          };
          break;
        }
        case "fixed": {
          check(!field(m).grain, "Select a row-level measure");
          const totals = new Map(
            [...group(rows, (row) => row[b])].map(([key, rs]) => [
              key,
              sum(rs.map((row) => row[m] ?? 0)),
            ]),
          );
          compute = (row) => totals.get(row[b]);
          meta.grain = b;
          break;
        }
        case "link": {
          const remote = S.fieldsOf(r.source);
          const col = remote.find((f) => f.field === r.column);
          check(
            col && remote.some((f) => f.field === r.foreign),
            "Choose remote key and column",
          );
          const index = group(S.D[r.source], (row) => row[r.foreign]);
          check(
            [...index.values()].every(
              (rs) =>
                rs.length === 1 ||
                (r.cardinality === "distinct attribute" &&
                  col.kind !== "measure" &&
                  new Set(rs.map((x) => x[r.column])).size === 1),
            ),
            "Duplicate remote key would multiply rows. Pick a unique key.",
          );
          if (r.cardinality === "one to one")
            check(
              group(rows, (row) => row[k]).size === rows.length,
              "Duplicate local key",
            );
          check(
            rows.some((row) => row[k] != null && index.has(row[k])),
            "No matching keys",
          );
          compute = (row) =>
            row[k] == null ? null : (index.get(row[k])?.[0][r.column] ?? null);
          meta.kind = col.kind;
          if (col.kind === "measure") meta.grain = k;
          break;
        }
      }
      fields.set(name, meta);
      for (const row of rows) row[name] = compute(row);
    }
    return { rows, fields, field, conditions, paths, parameters };
  }
  function matches(row, f) {
    const value = String(row[f.field]),
      members = f.members || f.values.split("|");
    switch (f.comparison) {
      case "include":
        return members.includes(value);
      case "exclude":
        return !members.includes(value);
      case "greater":
        return row[f.field] != null && +value > +f.values;
      case "less":
        return row[f.field] != null && +value < +f.values;
      case "contains":
        return value.toLowerCase().includes(f.values.toLowerCase());
      default:
        throw Error("Unknown comparison");
    }
  }
  function aggregate(rows, f) {
    if (f.grain)
      rows = [...group(rows, (r) => r[f.grain]).values()].map((rs) => rs[0]);
    const xs = rows.map((r) => r[f.field]).filter(Number.isFinite);
    if (f.agg === "count") return xs.length;
    if (!xs.length) return null;
    switch (f.agg) {
      case "mean":
        return sum(xs) / xs.length;
      case "min":
        return Math.min(...xs);
      case "max":
        return Math.max(...xs);
      default:
        return sum(xs);
    }
  }
  function query(data, q, filters) {
    const { field } = data,
      f = field(q.measure);
    check(f.kind === "measure", "Select a measure");
    const rows = data.rows.filter((r) => filters.every((c) => matches(r, c)));
    const sections = group(rows, (r) => (q.section ? r[q.section] : ""));
    return [...sections].map(([section, rs]) => {
      const total = aggregate(rs, f);
      let marks = [...group(rs, (r) => r[q.axis])].map(([key, part]) => ({
        key,
        part,
        v: aggregate(part, f),
      }));
      const compare = (a, b) =>
        a.v == null ? 1 : b.v == null ? -1 : b.v - a.v;
      marks.sort(compare);
      let rank = 0;
      marks.forEach((m, i) => {
        if (!i || m.v !== marks[i - 1].v) rank = i + 1;
        m.rank = rank;
      });
      if (q.top) marks = marks.filter((m) => m.rank <= q.top);
      if (q.order.startsWith("name"))
        marks.sort((a, b) =>
          String(a.key).localeCompare(String(b.key), undefined, {
            numeric: true,
          }),
        );
      if (["value ascending", "name descending"].includes(q.order))
        marks.reverse();
      let running = 0;
      marks.forEach((m, i) => {
        running += m.v ?? 0;
        const recent = marks
          .slice(Math.max(0, i - 2), i + 1)
          .map((x) => x.v)
          .filter(Number.isFinite);
        m.result =
          m.v == null
            ? null
            : {
                value: m.v,
                "running total": running,
                "percent of total": total ? (100 * m.v) / total : null,
                rank: m.rank,
                difference:
                  i && marks[i - 1].v != null ? m.v - marks[i - 1].v : null,
                "moving average": sum(recent) / recent.length,
              }[q.calculation];
      });
      return { section, total, marks };
    });
  }
  const dialog = document.createElement("dialog");
  dialog.id = "book";
  dialog.setAttribute("aria-label", "Workbook");
  document.body.append(dialog);
  dialog.onkeydown = (e) => e.stopPropagation();
  const el = (p, tag, text, cls) => A.h(tag, cls, text, p);
  const line = (p) => el(p, "div", null, "row");
  let status;
  function safe(fn) {
    return (e) => {
      try {
        fn(e);
        A.blip("pick");
      } catch (err) {
        status.textContent = err.message;
        A.blip("err");
      }
    };
  }
  function button(p, text, fn, cls) {
    const b = el(p, "button", text, cls);
    b.onclick = safe(fn);
    if (p === choices || cls === "mark") {
      b.setAttribute("aria-keyshortcuts", "Control+Enter Shift+Enter");
      b.onkeydown = (e) => {
        if (e.key === "Enter" && (e.ctrlKey || e.shiftKey || e.metaKey)) {
          e.preventDefault();
          b.onclick(e);
        }
      };
    }
    return b;
  }
  function control(p, key, list, value, label = key) {
    const wrap = el(p, "label", label);
    const input = el(wrap, list ? "select" : "input");
    input.name = key;
    if (list)
      for (const item of list) {
        const [id, text] = Array.isArray(item) ? item : [item, item];
        el(input, "option", text).value = id;
      }
    if (value != null) input.value = value;
    return input;
  }
  const read = (p) =>
    Object.fromEntries(
      [...p.querySelectorAll("[name]")].map((x) => [x.name, x.value]),
    );
  const fold = (p, title) => {
    const d = el(p, "details");
    el(d, "summary", title);
    return d;
  };
  const cache = new Map();
  let book,
    data,
    selected = [],
    picked = [],
    anchor,
    results,
    filters,
    choices,
    search,
    form,
    view,
    editing = -1;
  function start(ds) {
    const fs = S.fieldsOf(ds);
    return {
      ds,
      name: S.byId("datasets", ds).title,
      rules: [],
      filters: [],
      sheets: [],
      trail: [],
      q: {
        axis: fs.find((f) => f.kind !== "measure").field,
        measure: fs.find((f) => f.kind === "measure")?.field || "",
        section: "",
        top: "",
        order: options("order")[0],
        calculation: "value",
        chart: "Bars",
        colour: "#12786b",
        caption: "",
        tooltip: "{key} · {value}",
      },
    };
  }
  function validate(next) {
    const d = model(next);
    for (const f of [
      ...next.filters,
      ...next.trail.flatMap((t) => t.filters),
    ]) {
      d.field(f.field);
      check(
        options("comparison").includes(f.comparison) &&
          typeof f.values === "string" &&
          (!f.members || Array.isArray(f.members)),
        "Invalid filter",
      );
    }
    for (const q of [next.q, ...next.sheets, ...next.trail.map((t) => t.q)]) {
      d.field(q.axis);
      if (q.section) d.field(q.section);
      if (next.ran || q.measure)
        check(d.field(q.measure).kind === "measure", "Expected measure");
      for (const key of ["order", "calculation", "chart"])
        check(options(key).includes(q[key]), "Invalid " + key);
      check(
        /^#[a-f0-9]{6}$/i.test(q.colour) && typeof q.tooltip === "string",
        "Invalid formatting",
      );
    }
    return d;
  }
  function open(next, message = "") {
    const compiled = validate(next);
    book = next;
    data = compiled;
    cache.set(book.ds, book);
    picked = [];
    selected = [];
    editing = -1;
    anchor = null;
    dialog.replaceChildren();
    const head = line(dialog);
    const title = control(
      head,
      "workbook",
      null,
      book.name,
      "Workbook · " + book.ds,
    );
    title.onchange = () => (book.name = title.value);
    button(head, "Save", () => {
      localStorage.setItem("suite.book." + book.ds, JSON.stringify(book));
      status.textContent = "Saved in this browser";
    });
    button(head, "Reopen", () => {
      const saved = localStorage.getItem("suite.book." + book.ds);
      check(saved, "Save a workbook first");
      open(JSON.parse(saved), "Reopened");
    });
    button(head, "Close", () => dialog.close());
    status = el(dialog, "output", message);
    const grid = el(dialog, "div", null, "grid"),
      left = el(grid, "section"),
      right = el(grid, "section");
    search = control(
      left,
      "search",
      null,
      "",
      "Find objects · Ctrl or Shift to select",
    );
    search.type = "search";
    search.oninput = objects;
    choices = el(left, "div", null, "objects");
    button(left, "Use selection", applySelection);
    el(left, "div", null, "fits");
    const modelPane = fold(right, "Model · " + book.rules.length + " rules");
    const action = control(
      modelPane,
      "operationType",
      R.model.map((r) => [r.id, r.label]),
      "folder",
      "Add a rule",
    );
    form = el(modelPane, "div");
    action.onchange = () => {
      editing = -1;
      editor(action.value);
    };
    editor(action.value);
    book.rules.forEach((r, i) => {
      const row = line(modelPane);
      button(row, "Edit " + (i + 1), () => {
        editing = i;
        action.value = r.id;
        editor(r.id, r);
      });
      button(row, "Remove " + (i + 1), () =>
        open(
          { ...book, rules: book.rules.filter((_, j) => i !== j) },
          "Removed rule",
        ),
      );
      el(
        row,
        "span",
        rule(r.id).label +
          " · " +
          rule(r.id)
            .inputs.split("|")
            .map((k) => r[k])
            .join(" → "),
      );
    });
    const transfer = fold(left, "Share workbook");
    const text = el(transfer, "textarea");
    text.setAttribute("aria-label", "Workbook JSON");
    button(transfer, "Copy out", () => {
      text.value = JSON.stringify(book);
      text.select();
      status.textContent =
        "Copy the selected definition. It includes filters and excludes source rows.";
    });
    button(transfer, "Open JSON", () => {
      const next = JSON.parse(text.value);
      check(next.ds === book.ds, "Choose dataset " + next.ds + " first");
      open(next, "Opened definition");
    });
    objects();
    const shelf = el(right, "div", null, "drop");
    shelf.textContent = "Result objects · drop dimensions and a measure here";
    shelf.ondragover = (e) => e.preventDefault();
    shelf.ondrop = safe((e) => {
      e.preventDefault();
      applySelection();
    });
    view = line(right);
    queryForm();
    filters = el(right, "div");
    filterForm();
    results = el(right, "section");
    if (book.ran) draw();
  }
  function objects() {
    choices.replaceChildren();
    const visible = [...data.fields.values()].filter((f) =>
      [f.label, f.field, f.folder, f.about]
        .join(" ")
        .toLowerCase()
        .includes(search.value.toLowerCase()),
    );
    const ordered = [];
    for (const [folder, fs] of group(visible, (f) => f.folder || "Objects")) {
      el(choices, "strong", folder);
      for (const f of fs) {
        const k = f.field;
        ordered.push(k);
        const b = button(
          choices,
          (f.parent ? "detail of " + f.parent : f.kind) + " · " + f.label,
          (e) => {
            if (e.shiftKey && ordered.includes(anchor)) {
              const a = ordered.indexOf(anchor),
                z = ordered.indexOf(k);
              selected = ordered.slice(Math.min(a, z), Math.max(a, z) + 1);
            } else {
              anchor = k;
              selected =
                e.ctrlKey || e.metaKey
                  ? selected.includes(k)
                    ? selected.filter((x) => x !== k)
                    : selected.concat(k)
                  : [k];
            }
            refresh();
          },
        );
        b.dataset.key = k;
        b.title = [k, f.about, f.source_field].join(" · ");
        b.draggable = true;
        b.ondragstart = (e) => {
          if (!selected.includes(k)) selected = [k];
          refresh();
          e.dataTransfer.setData("text/plain", selected.join(","));
        };
      }
    }
    refresh();
  }
  function refresh() {
    suggest();
    for (const b of choices.querySelectorAll("button"))
      b.setAttribute("aria-pressed", selected.includes(b.dataset.key));
    if (selected.length)
      status.textContent =
        selected.join(" → ") + " · " + data.field(selected.at(-1)).about;
  }
  function lists() {
    const all = [...data.fields.keys()],
      measures = all.filter((k) => data.field(k).kind === "measure");
    return {
      field: all,
      by: all,
      measure: measures,
      source: R.datasets.map((d) => d.id),
    };
  }
  function editor(id, existing = {}) {
    const spec = rule(id);
    form.replaceChildren();
    el(form, "div", spec.hint);
    const inputs = line(form),
      controls = {};
    for (const key of spec.inputs.split("|")) {
      if (key === "fields") {
        el(inputs, "span", "Uses selected objects");
        continue;
      }
      const remote = ["foreign", "column"].includes(key);
      const list = remote
        ? S.fieldsOf(controls.source.value).map((f) => f.field)
        : lists()[key] ||
          R.workbook.find((o) => o.id === key)?.options.split("|");
      controls[key] = control(
        inputs,
        key,
        list,
        existing[key] ?? (key === "field" ? selected[0] : undefined),
      );
    }
    if (controls.source)
      controls.source.onchange = () =>
        editor(id, { ...read(inputs), foreign: undefined, column: undefined });
    button(
      inputs,
      editing < 0 ? "Add rule" : "Update rule",
      () => {
        const row = { id, ...read(inputs) };
        if (controls.values)
          check(
            controls.values.value.split("|").every(Boolean),
            "Enter values",
          );
        if (spec.inputs.includes("fields"))
          row.fields = selected.length ? selected : existing.fields || [];
        const rules = book.rules.slice();
        rules[editing < 0 ? rules.length : editing] = row;
        open({ ...book, rules }, spec.label + " applied");
      },
      "primary",
    );
  }
  function queryForm() {
    view.replaceChildren();
    const { field, measure } = lists();
    const hints = { axis: field, section: ["", ...field], measure };
    for (const key of [
      "axis",
      "section",
      "measure",
      "order",
      "top",
      "calculation",
      "chart",
      "colour",
      "caption",
      "tooltip",
    ]) {
      const input = control(
        view,
        key,
        hints[key] || R.workbook.find((o) => o.id === key)?.options.split("|"),
        book.q[key],
      );
      if (key === "colour") input.type = "color";
      if (key === "top") {
        input.type = "number";
        input.min = 1;
        input.placeholder = "All";
      }
      if (key === "tooltip") input.title = "Insert {key}, {value} or {section}";
    }
    button(
      view,
      "Run",
      () => {
        const q = read(view);
        check(q.measure, "Choose a numeric measure");
        check(
          !q.top || (+q.top > 0 && Number.isInteger(+q.top)),
          "Enter a positive whole number",
        );
        book.q = q;
        book.ran = true;
        draw();
      },
      "primary",
    );
    button(view, "Pin sheet", () => {
      check(book.ran, "Run the query first");
      book.sheets.push({ ...book.q });
      draw();
    });
    for (const path of data.paths)
      button(view, path.name + " ›", () => {
        book.q.axis = path.fields[0];
        book.q.path = path.name;
        book.ran = true;
        queryForm();
        draw();
      });
  }
  // Match only the selected source objects. Never fill a required slot by surprise.
  function match(slots, keys) {
    if (!slots.length) return keys.length ? null : {};
    const [slot, ...rest] = slots;
    for (const key of keys) {
      if (!slot.kinds.includes(data.field(key).kind)) continue;
      const tail = match(
        rest,
        keys.filter((k) => k !== key),
      );
      if (tail) return { [slot.slot]: key, ...tail };
    }
    if (!slot.opt) return null;
    const tail = match(rest, keys);
    return tail ? { [slot.slot]: "-", ...tail } : null;
  }
  function suggest() {
    const list = choices.parentNode.querySelector(".fits");
    list.replaceChildren();
    if (
      !selected.length ||
      selected.length > 6 ||
      selected.some((k) => !S.fieldOf(book.ds, k))
    )
      return;
    for (const viz of R.viz) {
      const slots = S.slotsOf(viz);
      if (slots.some((s) => s.many)) continue;
      const enc = match(slots, selected);
      if (enc)
        button(list, viz.title, () => {
          dialog.close();
          A.setViz(viz.id, enc, true);
        });
    }
  }
  function applySelection() {
    const measures = selected.filter((k) => data.field(k).kind === "measure"),
      dims = selected.filter((k) => !measures.includes(k));
    check(
      measures.length === 1 && dims.length >= 1 && dims.length <= 2,
      "Pick one or two dimensions and one measure",
    );
    view.querySelector("[name=axis]").value = dims[0];
    view.querySelector("[name=section]").value = dims[1] || "";
    view.querySelector("[name=measure]").value = measures[0];
    const charts = view.querySelector("[name=chart]");
    charts.value = "Bars";
    status.textContent =
      "Fits " +
      selected.join(", ") +
      " · " +
      options("chart").join(", ") +
      ". Run to refresh.";
  }
  function filterForm() {
    const previous = filters.querySelector("[name=filter]")?.value;
    filters.replaceChildren();
    const row = line(filters);
    const key = control(row, "filter", lists().field, previous),
      mode = control(row, "comparison", options("comparison"));
    const values = control(
      row,
      "values",
      null,
      "",
      "Search values · | for several",
    );
    const lov = el(filters, "datalist");
    lov.id = "members";
    values.setAttribute("list", "members");
    function members() {
      lov.replaceChildren();
      const matching = data.rows.filter((r) =>
        book.filters.every((f) => matches(r, f)),
      );
      for (const v of new Set(matching.map((r) => r[key.value])))
        el(lov, "option", v).value = v;
    }
    key.onchange = () => {
      values.value = "";
      members();
    };
    members();
    button(row, "Filter", () => {
      check(values.value, "Choose a value");
      if (["greater", "less"].includes(mode.value))
        check(Number.isFinite(+values.value), "Enter a number");
      addFilter({
        field: key.value,
        comparison: mode.value,
        values: values.value,
      });
    });
    for (const c of data.conditions) button(row, c.name, () => addFilter(c));
    for (const p of data.parameters) {
      const input = control(row, p.name, null, p.amount);
      input.type = "number";
      input.step = "any";
      input.onchange = safe(() =>
        open(
          {
            ...book,
            rules: book.rules.map((r) =>
              r === p ? { ...r, amount: input.value } : r,
            ),
          },
          p.name + " updated",
        ),
      );
    }
    const active = line(filters);
    book.filters.forEach((f, i) =>
      button(active, [f.field, f.comparison, f.values, "×"].join(" "), () => {
        book.filters.splice(i, 1);
        book.trail = [];
        filterForm();
        draw();
      }),
    );
    if (book.trail.length)
      button(
        active,
        "Back · " + book.trail.map((t) => t.label).join(" › "),
        () => {
          const old = book.trail.pop();
          book.q = old.q;
          book.filters = old.filters;
          filterForm();
          queryForm();
          draw();
        },
      );
  }
  function addFilter(f) {
    book.filters.push(f);
    filterForm();
    draw();
  }
  function number(v, format) {
    if (!Number.isFinite(v)) return "—";
    if (format === "percent") return (100 * v).toFixed(1) + "%";
    return v.toLocaleString("en-US", {
      maximumFractionDigits: format === "integer" ? 0 : 2,
      ...(format === "currency" ? { style: "currency", currency: "USD" } : {}),
    });
  }
  // Export the displayed aggregates only. The deck has no scripts or external dependencies.
  function download(type, ext, content) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([content], { type }));
    a.download = book.ds + "-results." + ext;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  }
  function exportRows() {
    const rows = [["sheet", "section", "member", "value"]];
    results.querySelectorAll("article").forEach((panel, i) => {
      panel.querySelectorAll("table").forEach((table) => {
        const section = table.previousElementSibling?.matches("h4")
          ? table.previousElementSibling.textContent
          : "";
        for (const mark of table.querySelectorAll(".mark"))
          rows.push([i + 1, section, mark.dataset.member, mark.dataset.result]);
      });
    });
    const quote = (x) =>
      '"' +
      String(x)
        .replace(/^([\s]*[=+@-])/, "'$1")
        .replaceAll('"', '""') +
      '"';
    download(
      "text/csv",
      "csv",
      rows
        .map((row) =>
          row
            .map((v, i) => (i === 3 && row !== rows[0] ? v : quote(v)))
            .join(","),
        )
        .join("\r\n"),
    );
  }
  function deck() {
    const doc = document.implementation.createHTMLDocument(book.name);
    el(doc.head, "meta").setAttribute("charset", "utf-8");
    el(
      doc.head,
      "style",
      "body{margin:0;font:20px system-ui;color:#183844;scroll-snap-type:y proximity}article{box-sizing:border-box;min-height:100vh;padding:5vh 7vw;scroll-snap-align:start;break-after:page}table{width:100%}th,td{text-align:left;border-bottom:1px solid #ddd;padding:6px}button{background:white;color:inherit;border:0;font:inherit}.plot{display:inline-block;height:10px;margin-right:8px}@media print{article{min-height:0;padding:0}article:last-child{break-after:auto}}@page{size:landscape}",
    );
    for (const panel of results.querySelectorAll("article")) {
      for (const table of panel.querySelectorAll("table")) {
        const rows = [...table.rows].slice(1);
        for (let i = 0; i < rows.length; i += 12) {
          const page = el(doc.body, "article");
          el(
            page,
            "h2",
            book.name + " · " + panel.querySelector("strong").textContent,
          );
          if (table.previousElementSibling.matches("h4"))
            el(page, "h3", table.previousElementSibling.textContent);
          const copy = el(page, "table");
          copy.append(table.rows[0].cloneNode(true));
          for (const row of rows.slice(i, i + 12))
            copy.append(row.cloneNode(true));
        }
      }
    }
    check(doc.body.children.length, "No results to export");
    return "<!doctype html>" + doc.documentElement.outerHTML;
  }
  function printDeck() {
    const frame = document.createElement("iframe");
    frame.style.cssText = "position:fixed;left:-200vw;width:100vw;height:100vh";
    frame.tabIndex = -1;
    frame.onload = () => {
      frame.contentWindow.onafterprint = () => frame.remove();
      frame.contentWindow.print();
    };
    frame.srcdoc = deck();
    dialog.append(frame);
  }
  function exportImage() {
    const marks = [...results.querySelectorAll("article:first-of-type .mark")];
    check(marks.length, "No results to export");
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("width", 900);
    svg.setAttribute("height", 50 + marks.length * 28);
    function label(x, y, text) {
      const node = document.createElementNS(svg.namespaceURI, "text");
      node.setAttribute("x", x);
      node.setAttribute("y", y);
      node.textContent = text;
      svg.append(node);
    }
    label(10, 22, results.querySelector("strong").textContent);
    marks.forEach((b, i) => {
      const section = b.closest("table").previousElementSibling;
      label(
        10,
        50 + i * 28,
        (section.matches("h4") ? section.textContent + " · " : "") +
          b.closest("tr").cells[0].textContent,
      );
      label(650, 50 + i * 28, b.textContent);
    });
    download(
      "image/svg+xml",
      "svg",
      new XMLSerializer().serializeToString(svg),
    );
  }
  function draw() {
    results.replaceChildren();
    picked = [];
    if (!book.ran) {
      status.textContent = "Choose result objects and filters, then Run.";
      return;
    }
    const tools = line(results);
    button(tools, "CSV", exportRows);
    button(tools, "SVG table", exportImage);
    button(tools, "Slides · HTML", () => download("text/html", "html", deck()));
    button(tools, "Print / PDF", printDeck);
    const count = el(tools, "span", "Select rows with Ctrl or Shift");
    for (const comparison of ["include", "exclude"])
      button(
        tools,
        comparison === "include" ? "Keep selected" : "Exclude selected",
        () => {
          check(picked.length, "Select marks first");
          addFilter({
            field: book.q.axis,
            comparison,
            members: picked,
            values: picked.join("|"),
          });
        },
      );
    function select(e, key, keys) {
      if (e.shiftKey && picked.length && keys.includes(picked[0])) {
        const a = keys.indexOf(picked[0]),
          b = keys.indexOf(key);
        picked = keys.slice(Math.min(a, b), Math.max(a, b) + 1);
      } else if (e.ctrlKey || e.metaKey)
        picked = picked.includes(key)
          ? picked.filter((k) => k !== key)
          : picked.concat(key);
      else picked = [key];
      for (const b of results.querySelectorAll("article:first-of-type .mark"))
        b.setAttribute("aria-pressed", picked.includes(b.dataset.member));
      count.textContent = picked.length + " selected across sections";
    }
    [book.q, ...book.sheets].forEach((q, index) => {
      const panel = el(results, "article"),
        axis = data.field(q.axis),
        measure = data.field(q.measure);
      const head = line(panel);
      el(
        head,
        "strong",
        (index ? "Sheet " + index : "Results") +
          " · " +
          (q.caption || axis.label) +
          " → " +
          measure.label +
          " · " +
          measure.agg +
          " · " +
          q.calculation,
      );
      if (index)
        button(head, "Unpin", () => {
          book.sheets.splice(index - 1, 1);
          draw();
        });
      const details = [...data.fields.values()].filter(
        (f) => f.parent === q.axis,
      );
      const sections = query(data, q, book.filters);
      if (!sections.length) el(panel, "p", "No matches. Remove a filter.");
      for (const { section, total, marks } of sections) {
        if (q.section)
          el(panel, "h4", data.field(q.section).label + " · " + section);
        const table = el(panel, "table"),
          tr = el(table, "tr");
        for (const label of [
          q.caption || axis.label,
          ...details.map((f) => f.label),
          q.calculation === "value" ? measure.label : q.calculation,
        ])
          el(tr, "th", label);
        const max = Math.max(1, ...marks.map((m) => Math.abs(m.result)));
        const keys = marks.map((m) => String(m.key));
        for (const m of marks) {
          const key = String(m.key),
            name = axis.aliases?.get(key) ?? key;
          const row = el(table, "tr");
          el(row, "td", name);
          for (const f of details) {
            const vals = new Set(m.part.map((r) => r[f.field]));
            el(row, "td", vals.size === 1 ? [...vals][0] : "*");
          }
          const cell = el(row, "td");
          const value =
            q.calculation === "percent of total"
              ? m.result == null
                ? "—"
                : m.result.toFixed(2) + "%"
              : number(
                  m.result,
                  q.calculation === "rank" ? "integer" : measure.format,
                );
          const b = button(
            cell,
            value,
            (e) => {
              const path = data.paths.find((p) => p.name === q.path),
                next = path?.fields[path.fields.indexOf(q.axis) + 1];
              if (index)
                return addFilter({
                  field: q.axis,
                  comparison: "include",
                  values: key,
                  members: [key],
                });
              if (next && !e.ctrlKey && !e.metaKey && !e.shiftKey) {
                book.trail.push({
                  q: { ...q },
                  label: name,
                  filters: book.filters.slice(),
                });
                q.axis = next;
                queryForm();
                return addFilter({
                  field: axis.field,
                  comparison: "include",
                  values: key,
                  members: [key],
                });
              }
              select(e, key, keys);
            },
            "mark",
          );
          b.dataset.member = key;
          b.dataset.result = m.result ?? "";
          b.title = q.tooltip.replace(
            /\{(key|value|section)\}/g,
            (_, k) => ({ key: name, value, section })[k],
          );
          b.setAttribute("aria-label", name + " · " + b.title);
          if (q.chart !== "Table" && m.result != null) {
            const plot = el(b, "span", null, "plot");
            plot.style.background = q.colour;
            const width = (Math.abs(m.result) / max) * 135;
            if (q.chart === "Dots") {
              plot.style.marginLeft = width + "px";
              plot.style.width = "10px";
            } else plot.style.width = width + "px";
            b.prepend(plot);
          }
        }
        const foot = el(table, "tr");
        const label = el(foot, "th", "Subtotal · before top N");
        label.colSpan = 1 + details.length;
        el(foot, "th", number(total, measure.format));
      }
    });
    status.textContent =
      results.querySelectorAll("article:first-of-type .mark").length +
      " results · " +
      book.filters.length +
      " filters · " +
      book.sheets.length +
      " linked sheets";
  }
  document.querySelector("#workbook").onclick = () => {
    const ds = A.st.ds;
    open(cache.get(ds) || start(ds));
    dialog.showModal();
  };
})();
