# Three questions for the Codex fork

All values are invented. The gallery examples inspired the questions only. These are examples of recurring subjects, with no popularity ranking inferred.

* [Tableau Public weekday collection](https://public.tableau.com/app/search/vizzes/%23DataByWeekday) includes multiple bike trip studies by hour and weekday. Try time lines and a weekday heatmap. On Saturday at 14:00 the two marks are 134 visitors and 75 members. Their combined cell is 209.
* [Power BI retail dashboard](https://community.fabric.microsoft.com/discussions/datastoriesgallery/retail-store-sales-dashboard/20136) compares performance across time and locations. Try a signed bar and a scatterplot. Ceramics sales rise from $19,000 in October to $27,400 in November while profit falls to −$3,400. Keep zero visible. Disable part-to-whole area charts for this signed series.
* [Job hunt on r/dataisbeautiful](https://www.reddit.com/r/dataisbeautiful/comments/1otzjkn) uses a Sankey. Try a flow and a bar chart scoped to one source. The flow has 120 entrants, 148 transitions and one acceptance. An all-stage “148 applicants” card is wrong. There is no time axis here.

Open index.html directly. Rebuild with Python 3 using `python3 build.py` after editing rows or data. Each datasets.csv entry uses dataset (or id), label, source and about. Use fields.csv for types and units. The optional examples.csv sets initial axes, series or weight, and gallery filters. Views are matched independently of examples. Times should be sortable ISO strings. Measures are additive. Empty measures produce no mark.

Use Alt+M then Restore default to recover either layout. Escape dismisses a panel. Select a layer to bind fields, drag a field to that layer or choose a shelf with the keyboard. Undo restores the previous edit. Each dataset keeps an independent question for the life of the page. Gallery studies open with their own filters.

This is a small-data prototype. The flow compares source and destination totals as two columns. Entrants are outgoing edges of root stages in an acyclic process. A flow filter narrows the transition count while retaining the overall entrant count. Avoid interpreting these as unique people for arbitrary graphs.
