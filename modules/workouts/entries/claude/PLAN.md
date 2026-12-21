# Claude's plan (sealed before seeing other entries)

Shared kit `kit/` read by every page:
- `layer.js`: evaluates layer rows in the browser. New row kinds that replace the Tableau hacks:
  - measures `then` column: a measure of a measure (`avg across quarter`), no LOD, no table calc (H-NESTAGG).
  - fields `spans` (start, end, step): one row covers every slot it overlaps (H-DENSIFY, H-DTBIN).
  - axis `fill` value for empty slots (H-ZEROFILL).
  - `sort.csv`: an ordered list of keys (H-SORTHACK, H-PARAMSORT).
  - `layers.csv`: marks as stacked layers, each with its own mark/data/encoding and `when` (H-DUALAXIS, H-MARKLAYERS).
  - measures kind `nearest` / `distance` to another table (H-SPATIALCALC).
  - measures `rank within` / `top n within` (H-TOPNWITHIN).
  - `controls.csv`: controls set model values directly (H-PARAMACTION, H-PARAMSORT), and views pick a mode from a
    control (H-SHEETMODE).
  - bands and refs attach to any axis, ordinal or continuous (H-BANDCONT).
- `look-a` (Desk: light, calm, right rail drawers) and `look-b` (HUD: dark, inline pills, radial pocket), `feel.js`
  (hover/press, easing, mutable WebAudio ticks, off by default, reduced motion).

Pages: W01, W02, W03, W04 under entries/claude/<Wnn>/index.html, built by build.py from the pinned WOW data.
Each page has a "How Tableau did it / how Studio does it" drawer reading rows/fixes.csv.
