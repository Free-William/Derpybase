# Analytics: trend lines, forecasts, anomalies, clusters and conditional formatting, as rows

The analytics pane in Tableau and the analytics and conditional-formatting options in Power BI, in Studio's chart
engine. Every method is a row; the code only knows how to fit, and refuses what a row says it can't do.

![A trend line and a three-month forecast with its band, beside the incomplete months](../../../../docs/images/analytics-forecast.png)

| Rows | What they decide |
|---|---|
| [`rows/methods.csv`](rows/methods.csv) | Trend lines (linear, exponential, logarithmic, power, polynomial), forecast (Holt, with a band), anomalies (robust residuals), clusters (k-means, k by silhouette): parameters, minimum points, which charts, and what each tool does natively |
| [`rows/words.csv`](rows/words.csv) | The sentences the chart says about each overlay (R² and p-value, the forecast's error, the anomalies it found) |
| [`rows/formats.csv`](rows/formats.csv) | Conditional formatting on the crosstab: data bars, icons, above and below a value |

## Rules it keeps

- **Fits use complete periods only.** An incomplete month is named once and left out of the fit, so a half-filled
  month never bends the trend or the forecast.
- **No value is never zero.** Cells with no value get no bar, no icon and no shading; a forecast never starts from one.
- **Refusals in words.** An exponential or power trend on a zero or negative value, too few points, or the wrong chart
  is refused with the reason, not drawn wrong.
- **Each tool's native set is a row.** When you pick Tableau or Power BI fidelity, only what that tool draws natively
  stays on offer (`native_tableau`, `native_powerbi`).

![Clusters chosen by silhouette on a scatter, each centre marked](../../../../docs/images/analytics-clusters.png)

![Data bars, icons and a highlight rule on the crosstab, per measure](../../../../docs/images/format-crosstab.png)

## Evidence

```
node semantic-layer/ux/viz/analytics/test_analytics.js       # 65 checks
node semantic-layer/ux/viz/analytics/mutations.js            # 31 of 31 deliberate breaks caught
node semantic-layer/ux/viz/analytics/test_analytics_page.js  # 19 checks in Studio, in Chromium (needs Playwright)
```

The first two run in CI (`geometry.yml`).
