# Three questions for the Codex fork

All values are invented. The gallery examples inspired the questions only. These are examples of recurring subjects, with no popularity ranking inferred.

* [Tableau Public weekday collection](https://public.tableau.com/app/search/vizzes/%23DataByWeekday) includes multiple bike trip studies by hour and weekday. Try time lines and a weekday heatmap. On Saturday at 14:00 the two marks are 134 visitors and 75 members. Their combined cell is 209.
* [Power BI retail dashboard](https://community.fabric.microsoft.com/discussions/datastoriesgallery/retail-store-sales-dashboard/20136) compares performance across time and locations. Try a signed bar and a scatterplot. Ceramics sales rise from $19,000 in October to $27,400 in November while profit falls to −$3,400. Keep zero visible. Disable part-to-whole area charts for this signed series.
* [Job hunt on r/dataisbeautiful](https://www.reddit.com/r/dataisbeautiful/comments/1otzjkn) uses a Sankey. Try a flow and a bar chart scoped to one source. The flow has 120 entrants, 148 transitions and one acceptance. An all-stage “148 applicants” card is wrong. There is no time axis here.

Use rows/datasets.csv with data/<dataset>.csv and rows/fields.csv. Only the field schema was specified. Adapt the dataset header if needed. rows/examples.csv gives starter bindings, not a whitelist. For heatmap and Sankey the group column supplies numeric weight. For scatter keep each month as part of point identity. For hunt bars default to Applied. Keep the weekday order in file order. Copy stress/wide.csv to data/ and append stress metadata excluding headers only in a test copy. Run python3 verify.py here. build.py regenerates the fixtures and schemas, leaving curated examples intact.
