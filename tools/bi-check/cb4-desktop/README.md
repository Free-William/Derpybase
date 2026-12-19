# CB4: the same three tasks in Tableau and Power BI (BEAST, 2026-12-18)

Counts are in [`results.csv`](results.csv), with screenshots beside it. Tableau Desktop 2026.3 (20263.26.1120.1648) and Power BI Desktop 2.160.1151.0, both maximized on a 2560 by 1440 desktop, built from an empty file, no extensions or custom visuals added.

**Neither tool lets you click inside a tooltip chart to filter the page.** That is the one thing here both are blocked on. Everything about eras works in both, and care paths filter the pairs in one click each.

- **Building all three took 48 actions in Tableau and 50 in Power BI**, close enough to call even.
- **A trap in Tableau:** after a click on the dashboard, the tip's total changes but the chart inside it does not, so the two disagree. Extra setup may fix that; it was not tried.
- **A trap in Power BI:** a year used as a tooltip field is summed by default, and the custom tip silently does not appear until it is switched to "used as category".

**Added 2026-12-19, keyboard in Power BI:** the chart tooltip does open by keyboard. The way in is easy to miss, because focus walks through every axis label before it reaches the bars. The built-in list of shortcuts (press ?) gives Ctrl+H but not that. The chart was first selected with a click, so getting to it from the page by keys alone was not checked.

How it was counted: one action is a click, double-click, drag, menu pick, key command or typed path. The counts are the clean route. Wrong turns are left out: 3 in Tableau (a setting chosen by keyboard did not stick, a folded section, a drag that caught 13 years) and 5 in Power BI (a pop-up covering a button, two missed drops, a drag that moved the chart, the summed year).

Limits: one run, by an agent driving the mouse from screenshots, not a person. Seconds are not given because the run had fixed waits in it. Both tools were used in their authoring views, not as published pages. The reference `index.html` was not clicked through here, so this compares the two tools with each other and the known answers, not with our page.
