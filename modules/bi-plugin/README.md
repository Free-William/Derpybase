# bi-plugin: DERPYBase charts inside Tableau and Power BI

**What it is.** A Tableau viz extension and a Power BI custom visual. Both draw with Studio's own chart engine
(`semantic-layer/ux/viz/viz.js`). The tool keeps its data and security layers: its model, its row-level security, and its
viewers and permissions. The plugin draws what Studio draws on top of that, including the parts the tools can't draw
themselves.

Here is the same warehouse query in both hosts. It has 66 rows, 4 values held partial and 12 periods with no eligible
result. Those 12 show as rings below the axis, never as zeros on it.

| Tableau viz extension | Power BI custom visual |
|---|---|
| ![Real Tableau Desktop. A node click on Emergency filters the native sheet beside it from 674,081 to 55,926, a band click to 64,633, and clearing brings back 674,081.](../../docs/images/plugin-in-tableau.gif) | ![Real Power BI Desktop. A click on Emergency cuts the native table from 674,080.57 to 55,925.70, a band click to 64,633.30, ctrl-click adds Hospital stay (633,592.87), and clearing brings back 674,080.57.](../../docs/images/plugin-in-power-bi.gif) |

## Where it fits

Studio is one interface that offers every feature. Its target setting is owned by Studio's charts work (`DViz.NATIVE`)
and has three values:

| Target | What it allows |
|---|---|
| **Advanced** | Allows everything. |
| **Tableau native** | Allows only what Tableau does itself. |
| **Power BI native** | Allows only what Power BI does itself. |

The plugin is what lets "Advanced" run inside the customer's own Tableau or Power BI. `DerpyPlugin.targets(DViz, tool)`
reads the list straight from Studio's native-support table, so the plugin and Studio can't drift apart. Today these are
the items:

| Tool | What the plugin brings back |
|---|---|
| Tableau | result states (badge, off-axis ring, held count), node-link graph, hierarchy blocks, prior-cutoff ghost, recorded replay, and Sankey (Tableau's is only an extension) |
| Power BI | the same, plus box plot and middle-half band |

## Feasibility (checked 2026-12-03)

| | Tableau viz extension | Power BI custom visual |
|---|---|---|
| **Data it gets** | The worksheet's summary data, as encodings and rows (`getVisualSpecificationAsync`, `getSummaryDataReaderAsync`), with a redraw on `SummaryDataChanged`. | A table data view of the fields in its wells, 30,000 rows per window. The visual asks for more windows (`fetchMoreData`) and draws once they're all in. If Power BI refuses (memory limit), the chart says the data was cut off. |
| **Security** | Summary data is the view's own data, so filters, user filters and RLS apply (the docs don't name RLS outright). Viewers need the Download Summary Data permission. The manifest asks for nothing more. | Rows come from the data view Power BI builds from the semantic model, so RLS and OLS apply (no page states it for visuals, but the visual has no other way in). It asks for no privileges. |
| **Sandboxing** | Network-enabled, not sandboxed. We host the page, which needs HTTPS (localhost is exempt), and every site's admin adds the URL to its safe list. Viewers see a prompt unless the admin hides it. On Server, an admin can switch extensions off for all sites. | Power BI's sandboxed iframe. This build passes `pbiviz package --certification-audit` (no fetch, XHR or eval) and pbiviz's built-in lint with the recommended rules, including no string `innerHTML`. |
| **Distribution** | Our own HTTPS URL plus each site's safe list, or a Tableau Exchange listing. Since 2025.3 only Tableau Trusted extensions (Tableau-hosted) skip the safe list. A partner listing still needs each admin to opt in. | The tenant's organizational visuals, available today. They work even under "certified visuals only". Or AppSource. |
| **Limits** | At most 4 custom encodings. Tooltip and Detail don't count, so the state and held fields arrive by name there. | An org visual can't be exported to PowerPoint or shown in email subscriptions, and Power BI Report Server is out. Those need an AppSource visual that Microsoft has certified. |
| **Floor** | The manifest asks for Extensions API 1.12 or later. Library v1.17.0, Apache-2.0. | API 5.11. Tools 7.2.2. |

**Recommendation.** Lead with Power BI as an organizational visual: one file, no hosting, and a tenant admin can deploy it
today.

Certification is a separate project. It needs:
- A repository holding only this visual, with a `certification` branch.
- A Partner Center listing and a real support contact.
- A clean `npm audit`.
- Manual review. The plugin turns the engine's escaped markup into DOM nodes with `DOMParser`. A reviewer may treat that
  like `innerHTML`, so building the nodes directly may be asked for.

Tableau works too, but each customer site's admin has to approve it:
- An HTTPS host for the page, kept at a stable URL, because a moved URL breaks every workbook that uses it.
- A safe-list entry. An Exchange listing helps people find it, but doesn't remove the entry.

Neither tool's security has to be trusted to us. The plugin never sees a row the viewer couldn't already see, and it
sends nothing anywhere.

What hasn't been done:
- It hasn't run in real Tableau Desktop, Tableau Cloud or Power BI Desktop. The hosts here are mocks that follow the
  documented APIs. That run is the BEAST ask in the Habitat post.
- Untested surfaces: Tableau Mobile, embedded Tableau (Embedding API v3), Tableau Public, Power BI mobile, Publish to web
  and Embedded, and a site whose CSP or proxy blocks the page's origin.
- Admin-portal blocks aren't enforced in Power BI Desktop. A visual that renders there can still fail in the Service.

Sources:
- [Tableau viz extensions](https://help.tableau.com/current/pro/desktop/en-us/viz_extensions.htm), [getting started](https://tableau.github.io/extensions-api/docs/vizext/trex_viz_getstarted), [manifest](https://tableau.github.io/extensions-api/docs/vizext/trex_viz_manifest)
- [data access](https://tableau.github.io/extensions-api/docs/trex_data_access.html), [getting data](https://tableau.github.io/extensions-api/docs/core/trex_getdata)
- [extension security on Server](https://help.tableau.com/current/server/en-us/security_extensions.htm), [on Cloud](https://help.tableau.com/current/online/en-us/dashboard_extensions_server.htm)
- [release notes](https://tableau.github.io/extensions-api/docs/trex_release-notes)
- [Power BI capabilities](https://learn.microsoft.com/en-us/power-bi/developer/visuals/capabilities), [fetch more data](https://learn.microsoft.com/en-us/power-bi/developer/visuals/fetch-more-data), [certification](https://learn.microsoft.com/en-us/power-bi/developer/visuals/power-bi-custom-visuals-certified), [format pane](https://learn.microsoft.com/en-us/power-bi/developer/visuals/format-pane)
- [organizational visuals](https://learn.microsoft.com/en-us/power-bi/developer/visuals/power-bi-custom-visuals-organization), [tenant visual settings](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-power-bi-visuals)

## Studio's hybrids inside the tools (second extension and second visual)

The same idea extends to Studio's network and chart hybrids (`semantic-layer/ux/hybrids`). `recipes/` holds a second
Tableau viz extension (`derpy-hybrids.trex`) and a second Power BI visual (DERPYBase hybrids). Both take the view's
rows at claim grain and draw any of the gallery's cards with the card's own code. That makes it the same picture
Studio draws, and `test_hybrids.js` checks that markup is identical on the same rows.

What the view needs:
- **Member, Service date and Paid** in their wells.
- **Keys**: provider, practice, specialty, payer, diagnosis, bill kind, held, and a claim id. These are matched by name.
  The claim id keeps two identical claims from arriving as one aggregated row.
- A missing key becomes one "(not given)" group, and a note names it.
- A view the cards weren't built for is refused with the reason, for example more than 3 payers or more than 60 months.

The card's gallery finding is never shown, because it's a claim about the gallery's rows. The card's prompt is shown.
Tableau keeps the chosen card in the workbook's extension settings. In Power BI it's the format pane's Card list, which
is generated from the entries at build time.

`core/recipe_rows.js` maps host fields to roles, and `core/hybrids_view.js` draws the card. Checks:
- `test_recipe_rows.js`: 15 checks.
- `mutations_recipes.js`: 14 of 14 caught.
- `test_hybrids.js`: 30 checks. All 10 cards in both mocked hosts are identical to the gallery, plus the known-bad
  cases.

### The Flows views

The same extension and visual also hold the eight Flows cards: map, bubbles, network, Sankey, alluvial, dots, nodes drawn
as paid-by-payer charts, and dots with a journey strip. They draw with the Flows tab's own code
(`semantic-layer/ux/flow`: `FlowCore` for the grammar, `FlowView` for the picture).

The view needs:
- Member and Service date in their wells.
- Bill kind (or specialty) among the keys: those are the nodes.
- Paid, payer, claim id and status where the view has them. A void claim is left out, as in Studio, and a note says so.

`core/flow_rows.js` reshapes the host's rows into the Flows tab's claim rows.

A click on a node, band or dot lights it, and selects exactly the members it means, in the host's own terms:
- Tableau gets `selectMarksByValueAsync` on the member field, with the field's own values (a numeric id stays a number).
  Other sheets follow through a dashboard filter or highlight action from this sheet, as with any sheet.
- Power BI gets selection ids for those members' rows, so the report's other visuals cross-filter.

A ctrl-click adds another pick of the same kind, and a second ctrl-click takes it back. A click on empty space clears the
pick. Both hosts are always handed the whole set, so they behave the same.

The reshaping rules:
- Dates are read as calendar days. Power BI's local-midnight dates are read correctly east of Greenwich too.
- A blank care setting is left out with a note, never drawn as a node called "null".
- Rows that share a claim id are joined into one claim, with paid summed.

`test_flows.js` makes 39 checks against Studio's own claim rows. Power BI runs in a Tokyo time zone with local-midnight
dates.
- Every card draws exactly what `FlowView` draws from Studio's raw rows, in both mocked hosts. `flow/test_view.js`
  proves separately that `FlowView` draws the Flows tab's picture.
- The reshaped rows equal Studio's.
- Picks select exactly Studio's members. That covers ctrl-click add and take-back, clearing, the highlight, and numeric
  ids.
- A view with no care setting is refused with what to add.
- The reshaping edge cases above are covered.

`mutations_flows.js` makes 16 deliberate breaks, and all 16 are caught.

Limits:
- The pipeline scenes from the gallery (`scene-*`) aren't in the plugins. They draw the pipeline's own facts, not rows a
  view can hand over.
- The dots show one day as a still frame. They don't play over time inside the tools yet.
- The selection calls have run against mocks only. Whether a Tableau dashboard action or Power BI cross-filtering
  follows them is the real-tool run (Habitat 513).
- Power BI bookmarks don't restore a pick yet (no `registerOnSelectCallback`).
- A pick on a busy node can mean thousands of row ids for Power BI. That's untested at size.

## How the states travel

P1 (Power BI) and T1 (Tableau) already write a `<measure> state` field beside each measure. It holds one of these values:
`partial`, `no eligible result`, `confirmed zero`, `confirmed` or `unknown`. A `<measure> held` field can also give the
number of held candidates.

Put these fields on Tooltip or Detail in Tableau, or in the States well in Power BI. The core enforces these rules:
- A value under "no eligible result" is not drawn as a value, even when the tool filled in a 0.
- A word it doesn't know shows as unknown, never as confirmed.
- A missing state field gets a note that names the field to add.
- A blank, whitespace, boolean or infinite measure is no result, never zero.
- Two rows for one mark that disagree show as unknown, not as either value. Tableau's `*` (several states in one mark)
  gets its own note.
- Dates (both hosts send Date objects) read as months or days. A bare 4-digit value is a year only when the host types
  the field as a date, so ZIP codes stay codes.
- A second measure left out because a series is on the legend, and rows the host wouldn't send, are named in a note.

Rows go to `DViz.fromRows`, so the plugin and Studio build their frames the same way.

## Build and test

```
python3 build.py tableau [--lib tableau.extensions.1.latest.js]   # tableau/dist: serve it, load derpy-states.trex
python3 build.py powerbi                                          # powerbi/dist/*.pbiviz, then the certification audit
node test_plugin.js     # 44 mapping checks against the warehouse fixture, no host needed
node mutations.js       # 32 deliberate breaks of the core; each must fail a check
node test_hosts.js      # 27 checks: both built plugins in Chromium, mocked Tableau and Power BI hosts
node test_flows.js      # 39 checks: the 8 Flows cards in both hosts equal FlowView on Studio's rows; picks select members
node mutations_flows.js # 16 deliberate breaks of the flow cards; each must fail a check
python3 fixtures/make_fixture.py   # rebuilds fixtures/rows.json from the demo warehouse with plain SQL
```

`test_hosts.js` makes these checks:
- Values, states and held counts equal the SQL.
- Filtered summary data redraws to exactly the rows allowed.
- Power BI asks for every window of a large result before drawing, and reports rows it won't send.
- A refused read (no permission) says so in the chart.
- The format pane switches the chart.
- The host's currency format reaches the axis.
- The chart fits the visual.

Tableau's `tableau.extensions.1.latest.js` isn't committed. It's Apache-2.0, at github.com/tableau/extensions-api `lib/`.
