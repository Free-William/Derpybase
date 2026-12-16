// node test_workbook.js [SL01 ...] with Playwright. Each case starts from a fresh workbook.
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const inventory = fs
  .readFileSync(
    __dirname + "/../../../testing/usability/suite_parity.csv",
    "utf8",
  )
  .trim()
  .split(/\r?\n/)
  .slice(1);
const ids = inventory.map((line) => line.split(",")[0]);
assert.equal(new Set(ids).size, 41);
for (const line of inventory)
  assert.ok(
    line.endsWith(
      "node semantic-layer/ux/suite/test_workbook.js " + line.split(",")[0],
    ),
  );
async function run() {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 900 },
    });
    // Headless Chromium closes the print dialog immediately. Capture its document
    // at print time, then use the Chromium PDF backend on that same document.
    await page.addInitScript(() => {
      if (window !== window.top)
        window.addEventListener("beforeprint", () => {
          window.parent.document.body.dataset.printed =
            document.documentElement.outerHTML;
        });
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const cases = process.argv.slice(2);
    let pass = 0;
    for (const id of cases.length ? cases : ids) {
      errors.length = 0;
      try {
        const ds = ["SL01", "SL02", "SL08", "SL20"].includes(id)
          ? "gb-grades"
          : ["VW03", "VW05"].includes(id)
            ? "world"
            : "school";
        await page.goto(
          pathToFileURL(__dirname + "/suite.html").href +
            "?ds=" +
            ds +
            "&viz=" +
            (ds === "world" ? "scatter" : "bar") +
            "&case=" +
            id,
        );
        await page.click("#workbook", { timeout: 4000 });
        await page.evaluate(async (id) => {
          const $ = (s) => document.querySelector("#book " + s),
            all = (s) => [...document.querySelectorAll("#book " + s)];
          const ok = (v, reason) => {
            if (!v) throw Error(reason + " · " + $("output").textContent);
          };
          const get = (name) => $('[name="' + name + '"]');
          const fire = (el, type) =>
            el.dispatchEvent(new Event(type, { bubbles: true }));
          const change = (el, v) => {
            el.value = v;
            ok(el.value === String(v), "Invalid option " + v);
            fire(el, "change");
          };
          const click = (name) => {
            const b = all("button").find((b) => b.textContent === name);
            ok(b, "Missing " + name);
            b.click();
          };
          const object = (k) => $('[data-key="' + k + '"]');
          const pick = (...keys) =>
            keys.forEach((k, i) =>
              object(k).dispatchEvent(
                new MouseEvent("click", { ctrlKey: i > 0 }),
              ),
            );
          const set = (values, p = document.querySelector("#book")) => {
            for (const [k, v] of Object.entries(values))
              change(p.querySelector('[name="' + k + '"]'), v);
          };
          const add = (id, values, valid = true) => {
            change(get("operationType"), id);
            const pane = get("operationType").closest("details");
            pane.open = true;
            set(values, pane);
            click("Add rule");
            ok(
              valid ? !pane.isConnected : pane.isConnected,
              "Unexpected rule outcome " + id,
            );
          };
          const run = (q = {}) => {
            set(q);
            click("Run");
            ok($("article"), "Missing results");
          };
          const marks = () => all("article:first-of-type .mark");
          const vals = () => marks().map((b) => Number(b.dataset.result));
          const names = () => marks().map((b) => b.dataset.member);
          const filter = (field, comparison, values) => {
            set({ filter: field, comparison, values });
            click("Filter");
          };
          const status = () => $("output").textContent;
          const source = SUITE.D[SUITE_APP.st.ds];
          const total = (rs, k) => rs.reduce((a, r) => a + r[k], 0);
          const rows = (k, v) => source.filter((r) => String(r[k]) === v);
          const q = { axis: "subject", measure: "students" };
          const join = {
            field: "short_name",
            source: "gb-attendance",
            foreign: "short_name",
            column: "level",
            cardinality: "distinct attribute",
            name: "campus",
          };
          const path = () => {
            pick("term", "subject");
            add("path", { name: "Calendar" });
            run(q);
            click("Calendar ›");
            marks()[0].click();
          };
          const setA = () =>
            add("set", {
              field: "subject",
              values: "Math|Science",
              name: "STEM",
            });
          switch (id) {
            case "SL01":
            case "SL20":
              set({ workbook: "District" });
              add("link", join);
              run({ axis: "campus", measure: "rows" });
              ok(
                names().includes("Elementary") &&
                  vals().reduce((a, b) => a + b, 0) === total(source, "rows"),
                "Lookup totals",
              );
              click("Save");
              click("Reopen");
              ok(
                get("workbook").value === "District" &&
                  object("campus") &&
                  names().includes("High"),
                "Named source replay",
              );
              break;
            case "SL02":
              add("link", { ...join, cardinality: "one to one" }, false);
              ok(status().includes("Duplicate"), "Cardinality refusal");
              add("link", join);
              click("Edit 1");
              ok(
                get("cardinality").value === "distinct attribute",
                "Visible relationship",
              );
              change(get("cardinality"), "many to one");
              click("Update rule");
              ok(status().includes("Duplicate remote"), "Revalidate edit");
              break;
            case "SL03":
              pick("term", "school");
              add("folder", { name: "Campus" });
              ok(
                all(".objects strong").some(
                  (b) =>
                    b.textContent === "Campus" &&
                    b.nextSibling.dataset.key === "school" &&
                    b.nextSibling.nextSibling.dataset.key === "term",
                ),
                "Grouped objects",
              );
              break;
            case "SL04":
              add("detail", { field: "term", by: "period" });
              run({ axis: "period", measure: "students" });
              ok(
                object("term").textContent.includes("detail") &&
                  $("table").textContent.includes("Fall") &&
                  $("table").textContent.includes("Spring"),
                "Detail projection",
              );
              break;
            case "SL05":
            case "VW10":
              path();
              ok(
                get("axis").value === "subject" && marks().length === 5,
                "Drill",
              );
              const back = all("button").find((b) =>
                /^Back · (Fall|Spring)/.test(b.textContent),
              );
              ok(back, "Breadcrumb");
              back.click();
              ok(marks().length === 2 && get("axis").value === "term", "Back");
              break;
            case "SL06":
              add(
                "formula",
                { name: "twice", expression: "missing * 2" },
                false,
              );
              ok(
                !object("twice") && status().includes("Unknown field"),
                "Bad formula",
              );
              add("formula", { name: "twice", expression: "students * 2" });
              run({ ...q, measure: "twice" });
              ok(
                vals().every(
                  (v, i) =>
                    v === 2 * total(rows("subject", names()[i]), "students"),
                ),
                "Calculation",
              );
              break;
            case "SL07":
              add("fixed", {
                measure: "students",
                by: "subject",
                name: "base",
              });
              filter("term", "include", "Fall");
              run({ ...q, measure: "base" });
              ok(
                vals().every(
                  (v, i) =>
                    v === total(rows("subject", names()[i]), "students"),
                ),
                "Fixed before filter",
              );
              break;
            case "SL08":
              run({ axis: "short_name", measure: "rows" });
              const prior = vals().join();
              add("link", { ...join, column: "category" }, false);
              ok(
                status().includes("Duplicate") &&
                  !object("campus") &&
                  prior === vals().join(),
                "Fan-out refusal",
              );
              ok(
                $("[name=context]"),
                "Missing independent join contexts and loop resolution",
              );
              break;
            case "SL09":
              add("default", {
                measure: "students",
                aggregation: "max",
                format: "currency",
              });
              run(q);
              ok(
                marks().every(
                  (b) =>
                    b.textContent.includes("$") &&
                    +b.dataset.result ===
                      Math.max(
                        ...rows("subject", b.dataset.member).map(
                          (r) => r.students,
                        ),
                      ),
                ),
                "Measure defaults",
              );
              break;
            case "SL10":
              ok(
                object("school").title.includes("campuses") &&
                  object("school").title.includes("NameOfInstitution"),
                "Description and source",
              );
              break;
            case "SL11":
              add("alias", {
                field: "subject",
                values: "Math",
                name: "Arithmetic",
              });
              run(q);
              ok(
                names().includes("Math") &&
                  $("table").textContent.includes("Arithmetic"),
                "Alias with stable key",
              );
              break;
            case "SL12":
              add("group", {
                field: "subject",
                values: "Math|Science",
                name: "STEM",
              });
              run({ ...q, axis: "STEM" });
              ok(
                names().length === 4 &&
                  vals()[names().indexOf("STEM")] ===
                    total(
                      rows("subject", "Math").concat(
                        rows("subject", "Science"),
                      ),
                      "students",
                    ),
                "Group total",
              );
              break;
            case "SL13":
              setA();
              add("set", { field: "subject", values: "Science", name: "lab" });
              add("combine", {
                field: "STEM",
                by: "lab",
                operation: "difference",
                name: "onlyMath",
              });
              run({ ...q, axis: "onlyMath" });
              ok(
                names().includes("Out") &&
                  vals()[names().indexOf("In")] ===
                    total(rows("subject", "Math"), "students"),
                "Set difference",
              );
              break;
            case "SL14":
              add("bin", { measure: "students", width: 10, name: "tens" });
              run({ ...q, axis: "tens" });
              ok(
                names().length > 1 &&
                  names().every(
                    (k, i) =>
                      vals()[i] ===
                      total(
                        source.filter(
                          (r) => Math.floor(r.students / 10) * 10 === +k,
                        ),
                        "students",
                      ),
                  ),
                "Bin membership",
              );
              break;
            case "SL15":
              add("parameter", { name: "rate", amount: 2 });
              add("formula", { name: "cost", expression: "students * rate" });
              run({ ...q, measure: "cost" });
              const first = vals()[0];
              change(get("rate"), 3);
              ok(vals()[0] === first * 1.5, "Reader parameter");
              break;
            case "SL16":
              add("condition", {
                field: "subject",
                comparison: "include",
                values: "Math",
                name: "Math only",
              });
              run(q);
              click("Math only");
              ok(names().join() === "Math", "Saved filter");
              break;
            case "SL17":
              change(get("filter"), "subject");
              ok(
                all("#members option").length === 5 &&
                  get("values").list.id === "members",
                "List of values",
              );
              filter("subject", "include", "Math");
              ok(all("#members option").length === 1, "Cascade");
              break;
            case "SL18":
              ok(
                !SUITE.D.school.some((r) => r.school === "Grand Bend High"),
                "Bundled client rows are visible without authentication",
              );
              break;
            case "SL19":
              run(q);
              const before = vals().join();
              add("rename", { field: "students", name: "Headcount" });
              ok(
                $("article").textContent.includes("Headcount") &&
                  before === vals().join(),
                "Stable IDs",
              );
              break;
            case "OS01":
              get("search").value = "tard";
              fire(get("search"), "input");
              ok(
                all(".objects button").length === 1 && object("tardies"),
                "Live search",
              );
              break;
            case "OS02":
              pick("school");
              object("grade_level").dispatchEvent(
                new MouseEvent("click", { shiftKey: true }),
              );
              object("students").dispatchEvent(
                new MouseEvent("click", { ctrlKey: true }),
              );
              click("Use selection");
              ok(
                get("axis").value === "school" &&
                  get("section").value === "grade_level" &&
                  get("measure").value === "students",
                "Range and Ctrl batch",
              );
              break;
            case "OS03":
              run(q);
              marks()
                .slice(0, 2)
                .forEach((b) =>
                  b.dispatchEvent(new MouseEvent("click", { ctrlKey: true })),
                );
              const keep = names().slice(0, 2);
              click("Keep selected");
              ok(names().join() === keep.join(), "Keep selected");
              break;
            case "OS04":
              filter("subject", "include", "Science");
              ok(!$("article"), "Premature result");
              run(q);
              ok(names().join() === "Science", "Filtered query");
              ok(
                !SUITE_DATA.school.rows.length,
                "Raw data loaded before query",
              );
              break;
            case "OS05":
              pick("subject", "students");
              ok(
                all(".fits button").some((b) => b.textContent === "Bars") &&
                  !all(".fits button").some((b) => b.textContent === "Lines"),
                "Fit selection",
              );
              pick("period", "students");
              click("Lines");
              ok(
                SUITE_APP.st.viz === "line" &&
                  SUITE_APP.st.enc.y === "students",
                "Apply fit",
              );
              break;
            case "OS06":
              pick("subject", "students");
              const dt = new DataTransfer();
              object("students").dispatchEvent(
                new DragEvent("dragstart", { dataTransfer: dt }),
              );
              $(".drop").dispatchEvent(
                new DragEvent("drop", { dataTransfer: dt }),
              );
              ok(
                get("axis").value === "subject" &&
                  get("measure").value === "students",
                "Batch drop",
              );
              break;
            case "OS07":
              ok(
                all("button,input,select").every((b) => b.tabIndex >= 0),
                "Focusable controls",
              );
              ok(
                !document.querySelector('#view .mk[tabindex="-1"]') &&
                  document.querySelector("#book [aria-keyshortcuts]"),
                "No verified keyboard route for every action",
              );
              break;
            case "VW01":
              filter("term", "include", "Fall");
              filter("subject", "exclude", "Math");
              filter("students", "greater", 60);
              run({ ...q, top: 2 });
              ok(
                names().length === 2 &&
                  !names().includes("Math") &&
                  names().every(
                    (k, i) =>
                      vals()[i] ===
                      total(
                        rows("subject", k).filter(
                          (r) => r.term === "Fall" && r.students > 60,
                        ),
                        "students",
                      ),
                  ),
                "Filtered top N",
              );
              break;
            case "VW02":
              run(q);
              filter("subject", "include", "Science|Math");
              ok(marks().length === 2, "Reader multiselect");
              click("subject include Science|Math ×");
              ok(marks().length === 5, "Remove");
              break;
            case "VW03":
              click("Close");
              const play = document.querySelector("#play");
              play.click();
              await new Promise((r) => setTimeout(r, 1750));
              ok(
                SUITE_APP.st.year !== 2020 && SUITE_APP.st.year > 1960,
                "Page playback",
              );
              play.click();
              break;
            case "VW04":
              run(q);
              const x = vals();
              for (const [calc, expected] of Object.entries({
                "running total": x[0] + x[1],
                difference: x[1] - x[0],
                rank: x[0] === x[1] ? 1 : 2,
                "moving average": (x[0] + x[1]) / 2,
                "percent of total": (100 * x[1]) / total(source, "students"),
              })) {
                run({ calculation: calc });
                ok(Math.abs(vals()[1] - expected) < 1e-8, calc);
              }
              break;
            case "VW05":
              click("Close");
              SUITE_APP.setViz("scatter", {
                x: "gdp_per_person",
                y: "life_expectancy",
                detail: "country",
                color: "region",
              });
              const actions = SUITE_ACTIONS.DO;
              for (const op of ["refavg", "refmed", "band", "cluster", "trend"])
                actions[op]();
              for (const cls of ["ovline", "ovband", "ovcent", "ovtrend"])
                ok(document.querySelector("#view ." + cls), cls);
              actions.forecast({
                info: { filt: ["country", "France"], m: "life_expectancy" },
              });
              ok(document.querySelector(".dspark .fc"), "Forecast");
              break;
            case "VW06":
              run(q);
              ok(vals()[0] > vals().at(-1), "Descending");
              run({ order: "value ascending" });
              ok(vals()[0] < vals().at(-1), "Ascending");
              run({ order: "name descending" });
              ok(
                names().join() === [...names()].sort().reverse().join(),
                "Name sort",
              );
              break;
            case "VW07":
              run({ ...q, caption: "Courses", colour: "#ff0000" });
              ok(
                $("th").textContent === "Courses" &&
                  $(".plot").style.background === "rgb(255, 0, 0)",
                "Axis and colour",
              );
              break;
            case "VW08":
              run({ ...q, tooltip: "Course {key} = {value}" });
              ok(
                marks().every(
                  (b) =>
                    b.title ===
                    "Course " + b.dataset.member + " = " + b.textContent,
                ),
                "Tooltip inserts",
              );
              break;
            case "VW09":
              run(q);
              click("Pin sheet");
              run({ axis: "term" });
              const chosen = $("article:nth-of-type(2) .mark");
              const n = +chosen.dataset.result;
              chosen.click();
              ok(
                marks().length === 2 &&
                  vals().reduce((a, b) => a + b, 0) === n &&
                  all("article:nth-of-type(2) .mark").length === 1,
                "Linked sheets",
              );
              break;
            case "VW11":
            case "VW12":
              run({ ...q, section: "term", top: 2, calculation: "rank" });
              ok(all("table").length === 2, "Sections");
              for (const table of all("table")) {
                const key = table.previousSibling.textContent
                  .split(" · ")
                  .at(-1);
                const rs = rows("term", key);
                const best = [...new Set(rs.map((r) => r.subject))].sort(
                  (a, b) =>
                    total(
                      rs.filter((r) => r.subject === b),
                      "students",
                    ) -
                    total(
                      rs.filter((r) => r.subject === a),
                      "students",
                    ),
                );
                ok(
                  [...table.querySelectorAll(".mark")].every(
                    (b, i) =>
                      b.dataset.member === best[i] &&
                      +b.dataset.result === i + 1,
                  ) && table.querySelectorAll(".mark").length === 2,
                  "Rank within " + key,
                );
                ok(
                  table.lastChild.lastChild.textContent ===
                    total(rs, "students").toLocaleString("en-US"),
                  "Subtotal " + key,
                );
              }
              break;
            case "VW13":
              run(q);
              filter("subject", "include", "Science");
              click("Pin sheet");
              click("Save");
              click("Copy out");
              const json = $("textarea").value;
              click("subject include Science ×");
              click("Reopen");
              ok(names().join() === "Science", "Reopen");
              $("textarea").value = json;
              click("Open JSON");
              ok(
                names().join() === "Science" && all("article").length === 2,
                "Shared definition",
              );
              break;
            case "VW14":
              run(q);
              click("Pin sheet");
              run({ axis: "term" });
              ok(all("article").length === 2, "Sheets for export");
              break;
            default:
              throw Error("Unknown case " + id);
          }
        }, id);
        if (id === "OS07") {
          await page.focus('#book [data-key="subject"]');
          await page.keyboard.press("Enter");
          await page.focus('#book [data-key="students"]');
          await page.keyboard.press("Control+Enter");
          await page
            .getByRole("button", { name: "Use selection", exact: true })
            .press("Enter");
          await page
            .getByRole("button", { name: "Run", exact: true })
            .press("Enter");
          assert.equal(await page.locator("#book .mark").count(), 5);
          await page.locator("#book .mark").first().press("Control+Enter");
          await page
            .getByRole("button", { name: "Keep selected", exact: true })
            .press("Enter");
          assert.equal(await page.locator("#book .mark").count(), 1);
        }
        if (id === "VW14") {
          for (const [name, needle] of [
            ["CSV", "sheet"],
            ["SVG table", "<svg"],
            ["Slides · HTML", "<article>"],
          ]) {
            const waiting = page.waitForEvent("download", { timeout: 4000 });
            await page.getByRole("button", { name, exact: true }).click();
            const file = await waiting;
            const content = fs.readFileSync(await file.path(), "utf8");
            assert.ok(content.includes(needle) && content.includes("Fall"));
            if (name === "Slides · HTML")
              assert.ok(
                content.includes("Science") && !content.includes("<script"),
              );
          }
          await page.getByRole("button", { name: "Print / PDF" }).click();
          await page.waitForFunction(
            () => document.body.dataset.printed,
            null,
            { timeout: 3000 },
          );
          const html = await page.evaluate(() => document.body.dataset.printed);
          assert.ok(html.includes("Science") && html.includes("Fall"));
          await page.goto("about:blank");
          await page.setContent(html);
          const pdf = await page.pdf({ preferCSSPageSize: true });
          assert.equal(pdf.subarray(0, 4).toString(), "%PDF");
        }
        assert.deepEqual(errors, []);
        console.log("PASS", id);
        pass++;
      } catch (e) {
        console.log(
          "FAIL",
          id,
          e.message.split("\n").slice(0, 2).join(" "),
          errors.join(" "),
        );
        process.exitCode = 1;
      }
    }
    console.log(pass + "/" + (cases.length || ids.length));
  } finally {
    await browser.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
