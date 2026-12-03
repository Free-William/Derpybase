# bi-plugin: DERPYBase charts inside Tableau and Power BI

**What it is.** A Tableau viz extension and a Power BI custom visual. Both draw with Studio's own chart engine
(`semantic-layer/ux/viz/viz.js`). The tool keeps its data and security layers: its model, its row-level security, and its
viewers and permissions. The plugin draws what Studio draws on top of that, including the parts the tools can't draw
themselves.

Here is the same warehouse query in both hosts. It has 66 rows, 4 values held partial and 12 periods with no eligible
result. Those 12 show as rings below the axis, never as zeros on it.

| Tableau viz extension | Power BI custom visual |
|---|---|
| ![Tableau](../../docs/images/bi-plugin-tableau.png) | ![Power BI](../../docs/images/bi-plugin-powerbi.png) |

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
| **Data it gets** | The worksheet's summary data, as encodings and rows (`getVisualSpecificationAsync`, `getSummaryDataReaderAsync`), with a redraw on `SummaryDataChanged`. | A table data view of the fields in its wells. The default is 30,000 rows, and `fetchMoreData` goes further. |
| **Security** | Summary data is what this viewer's worksheet shows, after filters, user filters and RLS. Viewers need the Download Summary Data permission. The manifest asks for nothing more. | Rows come through the semantic model, so RLS and OLS already applied. The visual asks for no privileges. |
| **Sandboxing** | Viz extensions are network-enabled: the page is hosted by us and runs in an iframe. It needs HTTPS (localhost is exempt), and the server admin must add its URL to the safe list. Viewers see a prompt unless the admin allows it. | It runs in Power BI's sandboxed iframe. Certification forbids fetch, XHR, eval and string HTML. **This build passes `pbiviz package --certification-audit` and Microsoft's lint.** |
| **Distribution** | Tableau Exchange listing, or the company's own URL plus the safe list. | AppSource (certified or not), or the tenant's organizational visuals. Org visuals work even under "certified visuals only". |
| **Limits** | At most 4 custom encodings, so the state and held fields arrive by name, on Tooltip or Detail. | The 30K rows per request default. Certified-only features include export to PowerPoint and display in email subscriptions. |
| **Floor** | The manifest asks for Extensions API 1.12 or later. Library v1.17.0, Apache-2.0. | API 5.11. Tools 7.2.2. |

**Recommendation.** Lead with Power BI. It is turnkey:
- One file.
- No hosting.
- Certifiable as built.
- A tenant can deploy it as an organizational visual today.

Tableau works too, but it needs two things the customer's admin has to approve:
- An HTTPS host for the page (a static bucket is enough).
- A safe-list entry.

The next step is a Tableau Exchange listing, which makes the safe list routine.

Neither tool's security has to be trusted to us. The plugin never sees a row the viewer couldn't already see, and it
sends nothing anywhere.

What hasn't been done:
- It hasn't run in real Tableau Desktop, Tableau Cloud or Power BI Desktop. The hosts here are mocks that follow the
  documented APIs.
- That run is the BEAST ask in the Habitat post.

Sources:
- [Tableau viz extensions](https://help.tableau.com/current/pro/desktop/en-us/viz_extensions.htm), [getting started](https://tableau.github.io/extensions-api/docs/vizext/trex_viz_getstarted), [manifest](https://tableau.github.io/extensions-api/docs/vizext/trex_viz_manifest)
- [data access](https://tableau.github.io/extensions-api/docs/trex_data_access.html), [getting data](https://tableau.github.io/extensions-api/docs/core/trex_getdata)
- [extension security on Server](https://help.tableau.com/current/server/en-us/security_extensions.htm), [on Cloud](https://help.tableau.com/current/online/en-us/dashboard_extensions_server.htm)
- [release notes](https://tableau.github.io/extensions-api/docs/trex_release-notes)
- [Power BI capabilities](https://learn.microsoft.com/en-us/power-bi/developer/visuals/capabilities), [certification](https://learn.microsoft.com/en-us/power-bi/developer/visuals/power-bi-custom-visuals-certified), [format pane](https://learn.microsoft.com/en-us/power-bi/developer/visuals/format-pane)

## How the states travel

P1 (Power BI) and T1 (Tableau) already write a `<measure> state` field beside each measure. It holds one of these values:
`partial`, `no eligible result`, `confirmed zero`, `confirmed` or `unknown`. A `<measure> held` field can also give the
number of held candidates.

Put these fields on Tooltip or Detail in Tableau, or in the States well in Power BI. The core enforces these rules:
- A value under "no eligible result" is not drawn as a value, even when the tool filled in a 0.
- A word it doesn't know shows as unknown, never as confirmed.
- A missing state field gets a note that names the field to add.

Rows go to `DViz.fromRows`, so the plugin and Studio build their frames the same way.

## Build and test

```
python3 build.py tableau [--lib tableau.extensions.1.latest.js]   # tableau/dist: serve it, load derpy-states.trex
python3 build.py powerbi                                          # powerbi/dist/*.pbiviz, then the certification audit
node test_plugin.js     # 30 mapping checks against the warehouse fixture, no host needed
node mutations.js       # 18 deliberate breaks of the core; each must fail a check
node test_hosts.js      # 24 checks: both built plugins in Chromium, mocked Tableau and Power BI hosts
python3 fixtures/make_fixture.py   # rebuilds fixtures/rows.json from the demo warehouse with plain SQL
```

`test_hosts.js` makes these checks:
- Values, states and held counts equal the SQL.
- Filtered summary data redraws to exactly the rows allowed.
- A refused read (no permission) says so in the chart.
- The format pane switches the chart.
- The host's currency format reaches the axis.
- The chart fits the visual.

Tableau's `tableau.extensions.1.latest.js` isn't committed. It's Apache-2.0, at github.com/tableau/extensions-api `lib/`.
