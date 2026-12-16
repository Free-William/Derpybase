"use strict";
const $ = (s) => document.querySelector(s),
  pack = JSON.parse($("#pack").textContent);
const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const unique = (a) => [...new Set(a)],
  fmt = (n) => n.toLocaleString("en-US", { maximumFractionDigits: 2 });
const roles = ["x", "y", "weight"],
  palette = ["var(--accent)", "var(--second)", "var(--third)"];
let data,
  fields,
  views,
  state,
  historyStack = [],
  saved = new Map(),
  gallery = false,
  panel = "",
  active = 0,
  search = "",
  drag = "",
  sound = false,
  audio;
try {
  sound = localStorage.getItem("studio-sound") === "on";
} catch {}
const field = (id) => fields.find((f) => f.field === id),
  label = (id) => field(id)?.label || id;
const matches = (k) =>
  fields.filter((f) =>
    k === "category" ? f.kind !== "measure" : f.kind === k,
  );
const view = (id) => pack.views.find((v) => v.id === id);
function binding(v) {
  const ex = pack.examples.find(
    (e) => e.dataset === data.dataset && e.view === v.id,
  );
  const layer = { id: v.id },
    used = [];
  for (const r of roles)
    if (v[r]) {
      const choices = matches(v[r])
        .map((f) => f.field)
        .filter((f) => !used.includes(f));
      const want = r === "weight" ? ex?.group : ex?.[r];
      if (!choices.length) return;
      layer[r] = choices.includes(want) ? want : choices[0];
      used.push(layer[r]);
    }
  if (ex && !v.weight && field(ex.group) && !used.includes(ex.group))
    layer.group = ex.group;
  return layer;
}
function load(key) {
  if (data) saved.set(data.dataset, state);
  data = pack.datasets.find((d) => d.dataset === key);
  fields = pack.fields.filter((f) => f.dataset === key);
  views = pack.views
    .map(binding)
    .filter(Boolean)
    .filter(
      (l) =>
        l.id !== "sankey" || data.records.every((row) => +row[l.weight] >= 0),
    );
  const preferred = pack.examples.find((e) => e.dataset === key)?.view;
  views.sort((a, b) => Number(b.id === preferred) - Number(a.id === preferred));
  state = saved.get(key) || { layers: [{ ...views[0] }], filters: {} };
  historyStack = [];
  active = 0;
  search = "";
  $("#dataset").value = key;
  render(
    (saved.has(key)
      ? "Resumed saved layers and filters. "
      : "New fields and bindings. ") +
      views.length +
      " fitting views · " +
      data.about,
  );
}
const filtered = () =>
  data.records.filter((row) =>
    Object.entries(state.filters).every(([k, v]) => row[k] === v),
  );
const sum = (rows, k) => rows.reduce((a, r) => a + Number(r[k]), 0);
function edit(change, msg) {
  historyStack.push(structuredClone(state));
  change();
  render(msg);
}
const txt = (x, y, s, a = "middle") =>
  `<text x="${x}" y="${y}" text-anchor="${a}">${esc(s)}</text>`;
const mark = (shape, desc) =>
  `<${shape}><title>${esc(desc)}</title></${shape.split(" ")[0]}>`;
const line = (x, y, X, Y, c = "var(--muted)", w = 1) =>
  `<line x1="${x}" y1="${y}" x2="${X}" y2="${Y}" stroke="${c}" stroke-width="${w}"/>`;
function chart(l, rows, mini = false) {
  const { x, y, id, weight, group } = l,
    k = weight || y;
  if (!rows.length) return "<p>No matching records. Clear a filter.</p>";
  if (id === "table") {
    const cols = fields.slice(0, mini ? 3 : fields.length);
    return (
      "<table><thead><tr>" +
      cols.map((f) => "<th>" + esc(f.label) + "</th>").join("") +
      "</tr></thead><tbody>" +
      rows
        .slice(0, mini ? 3 : rows.length)
        .map(
          (r) =>
            "<tr>" +
            cols.map((f) => "<td>" + esc(r[f.field]) + "</td>").join("") +
            "</tr>",
        )
        .join("") +
      "</tbody></table>"
    );
  }
  rows = rows.filter((r) => axes(l).every((a) => r[l[a]].trim() !== ""));
  if (!rows.length) return "<p>No complete values for these fields.</p>";
  if (field(x).kind === "time") rows.sort((a, b) => a[x].localeCompare(b[x]));
  const all = (f) => unique(rows.map((r) => r[f])),
    X = all(x),
    Y = all(y),
    G = group ? all(group) : [""];
  let svg = "",
    W = 900,
    H = !mini && state.layers.length === 2 && id !== "sankey" ? 190 : 330,
    L = 88,
    R = 870,
    T = 25,
    B = H - 38;
  if (id === "heatmap" && Y.length > 16) {
    H = Y.length * 20 + 65;
    B = H - 38;
  }
  const dx = (R - L) / X.length,
    dy = (B - T) / Y.length;
  const ticks = (list, pos, base, limit = 8) =>
    list
      .map((s, i) =>
        i % Math.ceil(list.length / limit)
          ? ""
          : txt(
              pos(i),
              base,
              s.includes("T") && field(x).kind === "time"
                ? s.slice(5, 10) + " " + s.slice(11, 16)
                : s.slice(0, 14),
            ),
      )
      .join("");
  if (id === "heatmap") {
    const cells = new Map();
    for (const r of rows) {
      const key = JSON.stringify([r[x], r[y]]);
      cells.set(key, (cells.get(key) || 0) + Number(r[k]));
    }
    const max = Math.max(1, ...Array.from(cells.values(), Math.abs));
    svg += ticks(X, (i) => L + (i + 0.5) * dx, B + 22, 24);
    Y.forEach((b, j) => {
      svg += txt(L - 8, T + (j + 0.6) * dy, b, "end");
      X.forEach((a, i) => {
        const n = cells.get(JSON.stringify([a, b]));
        if (n === undefined) return;
        svg += mark(
          `rect x="${L + i * dx}" y="${T + j * dy}" width="${dx * 0.94}" height="${dy * 0.92}" rx="3" fill="${palette[+(n < 0)]}" opacity="${0.09 + (0.91 * Math.abs(n)) / max}"`,
          [a, b, fmt(n)].join(" · "),
        );
      });
    });
  } else if (id === "sankey") {
    // Bipartite stage totals. Each ribbon has equal thickness at both ends.
    const scale =
      (B - T - 17 * (Math.max(X.length, Y.length) - 1)) /
      Math.max(1, sum(rows, k));
    if (scale <= 0 || rows.some((r) => +r[k] < 0))
      return "<p>Flow needs fewer stages and nonnegative weights.</p>";
    const sides = [X, Y].map((list, i) => {
      let top = T;
      return new Map(
        list.map((s) => {
          const n = sum(
              rows.filter((r) => r[i ? y : x] === s),
              k,
            ),
            start = top;
          svg += txt(
            i ? 670 : 230,
            top + (n * scale) / 2 + 5,
            s + " · " + fmt(n),
            i ? "start" : "end",
          );
          top += n * scale + 17;
          return [s, start];
        }),
      );
    });
    for (const r of rows) {
      const a = sides[0].get(r[x]),
        b = sides[1].get(r[y]),
        h = +r[k] * scale;
      svg += mark(
        `path d="M240 ${a + h / 2} C450 ${a + h / 2} 450 ${b + h / 2} 660 ${b + h / 2}" stroke="${palette[X.indexOf(r[x]) % 3]}" stroke-width="${h}" opacity=".76" fill="none"`,
        r[x] + " → " + r[y] + " · " + r[k],
      );
      sides[0].set(r[x], a + h);
      sides[1].set(r[y], b + h);
    }
  } else {
    const scatter = id === "scatter",
      points = new Map();
    rows.forEach((r, i) => {
      const g = group ? r[group] : "",
        key = scatter ? i : JSON.stringify([r[x], g]);
      const p = points.get(key) || {
        a: r[x],
        g,
        n: 0,
        desc: scatter
          ? Object.values(r).join(" · ")
          : [r[x], g].filter(Boolean).join(" · "),
      };
      p.n += +r[y];
      points.set(key, p);
    });
    const pp = [...points.values()],
      ns = pp.map((p) => p.n),
      low = Math.min(0, ...ns),
      high = Math.max(0, ...ns);
    const py = (n) => B - ((B - T) * (n - low)) / (high - low || 1);
    const min = scatter ? Math.min(...X) : 0,
      max = scatter ? Math.max(...X) : 1;
    const px = (a) =>
      scatter
        ? L + ((R - L) * (+a - min)) / (max - min || 1)
        : L + (X.indexOf(a) + 0.5) * dx;
    for (let i = 0; i <= 4; i++) {
      const n = low + ((high - low) * i) / 4,
        t = py(n);
      svg +=
        '<g opacity=".23">' +
        line(L, t, R, t) +
        "</g>" +
        txt(L - 10, t + 4, fmt(n), "end");
      if (scatter)
        svg += txt(
          L + ((R - L) * i) / 4,
          B + 23,
          fmt(min + ((max - min) * i) / 4),
        );
    }
    svg += line(L, py(0), R, py(0));
    if (!scatter) svg += ticks(X, (i) => L + (i + 0.5) * dx, B + 23, 6);
    G.forEach((g, j) => {
      const color = palette[j % 3],
        series = pp.filter((p) => p.g === g);
      if (id === "line")
        svg += `<polyline fill="none" stroke="${color}" stroke-width="3" points="${series.map((p) => px(p.a) + "," + py(p.n)).join(" ")}"/>`;
      for (const p of series) {
        const w = (dx * 0.78) / G.length,
          cx =
            px(p.a) +
            (id === "bar" || id === "dot" ? (j - (G.length - 1) / 2) * w : 0),
          cy = py(p.n);
        const shape =
          id === "bar"
            ? `rect x="${cx - w * 0.46}" y="${Math.min(cy, py(0))}" width="${w * 0.92}" height="${Math.max(0.6, Math.abs(cy - py(0)))}" rx="2"`
            : `circle cx="${cx}" cy="${cy}" r="${id === "line" && X.length > 40 ? 2 : 6}"`;
        svg += mark(shape + ' fill="' + color + '"', p.desc + " · " + fmt(p.n));
      }
    });
  }
  return `<svg style="min-height:${!mini && H > 330 ? H : 0}px" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(view(id).label + " · " + label(x) + " / " + label(y))}">${svg}</svg>`;
}
const button = (op, name, on = false) =>
  `<button data-op="${op}" aria-pressed="${on}">${esc(name)}</button>`;
const options = (pairs, current) =>
  pairs
    .map(
      ([value, name]) =>
        `<option value="${esc(value)}" ${current === value ? "selected" : ""}>${esc(name)}</option>`,
    )
    .join("");
const select = (title, op, pairs, current) =>
  `<label>${esc(title)}<select data-select="${op}">${options(pairs, current)}</select></label>`;
const axes = (l) => roles.filter((r) => l[r]);
const summary = (l, rows) => {
  const k = l.weight || l.y;
  if (l.id === "sankey") {
    const incoming = new Set(data.records.map((row) => row[l.y]));
    const starts = data.records.filter((row) => !incoming.has(row[l.x]));
    if (starts.length)
      return (
        fmt(sum(starts, k)) +
        " entrants overall · " +
        fmt(sum(rows, k)) +
        " transitions shown"
      );
  }
  if (!k) return rows.length + " records";
  return esc(
    label(k) + " · " + fmt(sum(rows, k)) + " " + (field(k).unit || ""),
  );
};
function legend(l, rows) {
  if (!l.group) return "";
  return unique(rows.map((r) => r[l.group]))
    .map((g, i) => `<span style="color:${palette[i % 3]}">● ${esc(g)}</span>`)
    .join(" ");
}
function drawer() {
  const l = state.layers[active];
  let html =
    '<div class="row"><h2>' +
    panel +
    "</h2>" +
    button("close", "Close ×") +
    "</div>";
  if (panel === "Views")
    return (
      html +
      "<p>Change layer " +
      (active + 1) +
      "</p>" +
      pack.views
        .map((v) =>
          views.some((b) => b.id === v.id)
            ? button("view-" + v.id, v.label, v.id === l.id)
            : "<p>" +
              esc(
                v.label +
                  " needs " +
                  roles
                    .map((r) => v[r])
                    .filter(Boolean)
                    .join(" + "),
              ) +
              "</p>",
        )
        .join(" ")
    );
  if (panel === "Filters")
    return (
      html +
      button("clear", "Clear filters") +
      fields
        .map((f, i) =>
          f.kind === "measure"
            ? ""
            : select(
                f.label,
                "filter-" + i,
                [
                  ["", "All"],
                  ...unique(data.records.map((r) => r[f.field])).map((v) => [
                    v,
                    v,
                  ]),
                ],
                state.filters[f.field],
              ),
        )
        .join("")
    );
  html +=
    "<p>Layer " +
    (active + 1) +
    " · Drag a field to a shelf or use its list.</p>";
  for (const r of [...axes(l), ...(!l.weight && l.x ? ["group"] : [])]) {
    const opts = matches(view(l.id)[r] || "category")
      .filter((f) => !axes(l).some((a) => a !== r && l[a] === f.field))
      .map((f) => [f.field, f.label]);
    if (r === "group") opts.unshift(["", "No grouping"]);
    html += `<div data-drop="${r}">${select(r.toUpperCase(), "role-" + r, opts, l[r])}</div>`;
  }
  return (
    html +
    '<input type="search" aria-label="Find a field" placeholder="Find a field…" value="' +
    esc(search) +
    '"><div id="fields"></div>'
  );
}
function list() {
  if (!$("#fields")) return;
  $("#fields").innerHTML = fields
    .map((f, i) =>
      (f.label + " " + f.field).toLowerCase().includes(search.toLowerCase())
        ? `<button class="field" draggable="true" data-op="field-${i}" title="${esc(f.about)}">${esc(f.label)} <small>${esc(f.kind)}</small></button>`
        : "",
    )
    .join("");
}
function target(l, f) {
  return ["weight", "y", "x", "group"].find((r) =>
    r === "group"
      ? l.x && !l.weight && f.kind !== "measure"
      : l[r] && matches(view(l.id)[r]).includes(f),
  );
}
function assign(i, r, f) {
  const l = state.layers[i];
  if (l.id === "table") {
    $("footer").textContent = "Records already shows every field.";
    return;
  }
  if (
    !r ||
    (!f && r !== "group") ||
    (f &&
      (!matches(view(l.id)[r] || "category").includes(f) ||
        axes(l).some((a) => a !== r && l[a] === f.field)))
  ) {
    $("footer").textContent = "Incompatible binding. Choose a different shelf.";
    return;
  }
  active = i;
  edit(
    () => {
      l[r] = f?.field;
      if (r !== "group" && l.group === l[r]) delete l.group;
    },
    "Layer " + (i + 1) + " → " + r + " · " + (f?.label || "None"),
  );
}
function preset(l) {
  const ex = pack.examples.find(
    (e) => e.dataset === data.dataset && e.view === l.id,
  );
  return ex?.filter &&
    field(ex.filter) &&
    data.records.some((row) => row[ex.filter] === ex.value)
    ? { [ex.filter]: ex.value }
    : {};
}
function render(msg) {
  const rows = filtered();
  $("#routes").innerHTML =
    button("suite", "Suite", !gallery) +
    " " +
    button("gallery", "Demo gallery", gallery);
  const cards = (gallery ? views : []).map((l) => {
    const ex = pack.examples.find(
      (e) => e.dataset === data.dataset && e.view === l.id,
    );
    return `<button class="card" data-op="open-${l.id}"><small>${esc(view(l.id).label)} ↗</small><h2>${esc(ex?.question || [label(l.x), label(l.y)].filter(Boolean).join(" × ") || data.label)}</h2>${chart(
      l,
      data.records.filter((row) =>
        Object.entries(preset(l)).every(([k, v]) => row[k] === v),
      ),
      true,
    )}<span>Open in Suite →</span></button>`;
  });
  const main = $("main");
  if (gallery)
    main.innerHTML =
      "<section><small>Demo gallery / " +
      views.length +
      " studies · open a study to edit</small><h1>" +
      esc(data.label) +
      "</h1><p>" +
      esc(data.about) +
      '</p><div class="grid">' +
      cards.join("") +
      "</div></section>";
  else {
    const tools = ["Views", "Fields", "Filters"]
      .map((p) => button(p, p, p === panel))
      .join(" ");
    const filters = Object.entries(state.filters)
      .map(([k, v]) =>
        button(
          "remove-" + fields.indexOf(field(k)),
          label(k) + " · " + v + " ×",
          true,
        ),
      )
      .join("");
    main.innerHTML = `<section><div class="row">${tools} ${button("layer", state.layers.length === 1 ? "+ Layer" : "− Layer 2")} ${historyStack.length ? button("undo", "Undo") : ""}</div>
 <small>${esc(data.source || "Dataset")} / ${rows.length} of ${data.records.length} records</small>
 <h1>${esc(data.label)}</h1>${filters ? "<div>" + filters + "</div>" : ""}
 ${state.layers
   .map(
     (l, i) =>
       `<article data-layer="${i}"><div class="row">${button("active-" + i, i + 1 + " / " + view(l.id).label, i === active)} <b>${summary(l, rows)}</b> ${legend(l, rows)}</div><div class="plot">${chart(l, rows)}</div><p>${esc(
         axes(l)
           .map((a) => label(l[a]))
           .join(" → "),
       )}</p></article>`,
   )
   .join("")}</section>${panel ? "<aside>" + drawer() + "</aside>" : ""}`;
    list();
  }
  $("footer").textContent = msg || data.about;
}
function appearance(id) {
  const theme = pack.themes.find((t) => t.id === id);
  document.body.className = id;
  for (const [key, val] of Object.entries(theme))
    document.body.style.setProperty("--" + key, val);
  $("#menu").innerHTML =
    pack.themes
      .map((t) => button("theme-" + t.id, t.label, t.id === id))
      .join(" ") +
    " " +
    button("reset", "Restore default") +
    " " +
    button("sound", sound ? "Sound on" : "Sound off", sound);
}
function menu(open) {
  $("#menu").hidden = !open;
  $("#anchor").setAttribute("aria-expanded", open);
}
let timer;
function hide() {
  clearTimeout(timer);
  timer = setTimeout(() => {
    if (!$("header").matches(":hover,:focus-within")) menu(false);
  }, 450);
}
$("header").onmouseenter = () => menu(true);
$("header").onmouseleave = hide;
$("header").onfocusout = hide;
$("#anchor").onclick = () => {
  menu(true);
  $("#menu button").focus();
};
document.onkeydown = (e) => {
  if (e.altKey && e.key.toLowerCase() === "m") {
    e.preventDefault();
    $("#anchor").click();
  }
  if (e.key === "Escape") {
    if (!$("#menu").hidden) {
      $("#anchor").focus();
      menu(false);
    } else if (panel) {
      const old = panel;
      panel = "";
      render();
      $('[data-op="' + old + '"]')?.focus();
    }
  }
};
function ping() {
  if (!sound || !window.AudioContext) return;
  audio ??= new AudioContext();
  const tone = audio.createOscillator(),
    gain = audio.createGain();
  gain.gain.value = 0.04;
  gain.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.08);
  tone.connect(gain).connect(audio.destination);
  tone.start();
  tone.stop(audio.currentTime + 0.09);
}
document.onclick = (e) => {
  const op = e.target.closest("[data-op]")?.dataset.op;
  if (!op) return;
  const [cmd, arg] = op.split("-");
  let focus = op;
  if (["theme", "reset", "sound"].includes(cmd)) {
    if (cmd === "sound") {
      sound = !sound;
      try {
        localStorage.setItem("studio-sound", sound ? "on" : "off");
      } catch {}
    }
    appearance(
      cmd === "sound" ? document.body.className : arg || pack.themes[0].id,
    );
    $("#anchor").focus();
    menu(false);
    $("footer").textContent =
      "Appearance · " +
      document.body.className +
      " · Sound " +
      (sound ? "on" : "off");
  } else if (cmd === "suite" || cmd === "gallery") {
    gallery = cmd === "gallery";
    render();
  } else if (["Views", "Fields", "Filters", "close"].includes(cmd)) {
    panel = cmd === panel || cmd === "close" ? "" : cmd;
    render();
    focus = panel ? "close" : "Fields";
  } else if (cmd === "active") {
    active = +arg;
    panel = "Fields";
    render();
    focus = "close";
  } else if (cmd === "layer") {
    edit(() => {
      if (state.layers.length === 1) {
        state.layers.push({ ...state.layers[0] });
        active = 1;
        panel = "Fields";
      } else {
        state.layers.pop();
        active = 0;
      }
    }, "Layers updated");
  } else if (cmd === "view" || cmd === "open") {
    edit(
      () => {
        const l = { ...views.find((v) => v.id === arg) };
        if (cmd === "open") {
          gallery = false;
          active = 0;
          state = { layers: [l], filters: preset(l) };
          panel = "";
        } else state.layers[active] = l;
      },
      view(arg).label + " selected",
    );
    focus = "Views";
  } else if (cmd === "undo") {
    state = historyStack.pop();
    active = Math.min(active, state.layers.length - 1);
    render("Previous question restored");
    focus = "Views";
  } else if (cmd === "remove" || cmd === "clear") {
    edit(() => {
      if (arg) delete state.filters[fields[arg].field];
      else state.filters = {};
    }, "Filter cleared");
    focus = "Filters";
  } else if (cmd === "field") {
    const f = fields[arg];
    assign(active, target(state.layers[active], f), f);
  }
  if (e.detail === 0)
    document.querySelector('[data-op="' + focus + '"]')?.focus();
  ping();
};
document.oninput = (e) => {
  if (e.target.type === "search") {
    search = e.target.value;
    list();
  }
};
document.onchange = (e) => {
  const t = e.target;
  if (t.id === "dataset") load(t.value);
  else if (t.dataset.select) {
    const [cmd, arg] = t.dataset.select.split("-");
    if (cmd === "filter") {
      const k = fields[arg].field;
      edit(() => {
        if (t.value) state.filters[k] = t.value;
        else delete state.filters[k];
      }, "Filter updated");
    } else assign(active, arg, field(t.value));
    $('[data-select="' + t.dataset.select + '"]')?.focus();
  }
  ping();
};
document.ondragstart = (e) => {
  const source = e.target.closest(".field");
  if (!source) {
    e.preventDefault();
    return;
  }
  drag = fields[source.dataset.op.split("-")[1]];
  e.dataTransfer.setData("text/plain", drag.label);
};
function zone(e) {
  const el = e.target.closest("[data-drop],[data-layer]");
  if (!el || !drag) return;
  const i = Number(el.dataset.layer ?? active),
    r = el.dataset.drop || target(state.layers[i], drag);
  return { el, i, r };
}
document.ondragover = (e) => {
  const z = zone(e);
  if (!z) return;
  e.preventDefault();
  $(".over")?.classList.remove("over");
  z.el.classList.add("over");
  $("footer").textContent =
    drag.label +
    " → Layer " +
    (z.i + 1) +
    " / " +
    (z.r || "incompatible") +
    (drag.kind === "measure" ? " · " + fmt(sum(filtered(), drag.field)) : "");
};
document.ondrop = (e) => {
  e.preventDefault();
  const z = zone(e);
  if (z) assign(z.i, z.r, drag);
  drag = "";
  $(".over")?.classList.remove("over");
};
document.ondragend = () => {
  if (drag) $("footer").textContent = "Drop cancelled";
  drag = "";
  $(".over")?.classList.remove("over");
};
$("#dataset").innerHTML = options(
  pack.datasets.map((d) => [d.dataset, d.label]),
);
appearance(pack.themes[0].id);
load(pack.datasets[0].dataset);
