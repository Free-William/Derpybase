# Accounts & Rights Game-HUD (`modules/accounts/hud.py`)

Interactive Game-HUD screen for **Role Admin**, **What-If**, and **Rights Audit**, built purely from `accounts.role_admin()`, `accounts.what_if()`, `accounts.rights_audit()`, and [`rows/hud-looks.csv`](rows/hud-looks.csv). Zero network calls; compiles to a self-contained single-file HTML page.

## Build and open

```sh
# Build one self-contained page (toggle between both P44 looks live with L or top-right button)
python modules/accounts/hud.py --out modules/accounts/out/accounts-hud.html

# Build both P44 default looks side-by-side
python modules/accounts/hud.py --both --out-dir modules/accounts/out

# Run HUD tests + existing accounts tests
python -m unittest modules/accounts/test_hud.py modules/accounts/test_accounts.py -v
```

## P44 · Two heavily varied looks (stored as rows in `rows/hud-looks.csv`)

Both looks read the exact same `role_admin`, `what_if`, and `rights_audit` rows and keep the live SVG authority flow graph always in view, with tools on the right:

| Look (`look_id`) | Canvas topology | Right-hand tool grammar | Palette & typography |
|---|---|---|---|
| **`tactical-command`** (*Tactical Overwatch*) | 3-column tactical power-conduit DAG (`Principals` → `Groups` → `Capabilities`) with glowing animated Bezier cables | Slim right-edge vertical icon rail (`52px` idle) + slide-over frosted drawers (`1`/`2`/`3` or click) | Dark slate-obsidian (`#0b1120`), neon emerald/amber/coral/cyan, geometric sans + HUD monospace |
| **`atelier-ledger`** (*Cartographer's Ledger*) | Stepped 3-tier drafting constellation with distinct geometric actor tokens (`circle`=user, `diamond`=agent, `hexagon`=group, `pill`=capability) | Floating right-hand inline mode chips + collapsible translucent dock (no vertical rail) | Warm ivory drafting paper (`#f6f1e7`), deep teal/ochre/crimson ink, serif display + monospace |

Press **`L`** (or click **Look** in the top-right) to switch between both looks live.

## U4 · The Gamer Check

Checked against four best-of game interfaces:

- ***Into the Breach*** — deterministic consequence preview before committing: selecting any hypothetical group join/leave in **What-If Lab** renders animated ghost conduits directly on the flow graph (`+N` cyan gain / `-N` crimson loss), shows column treatment shifts and capability deltas, and stamps `written: false` + the `whatif:...` kernel receipt without ever showing raw data values.
- ***Factorio*** — visible flow lines & compact right-hand telemetry: animated Bezier conduits distinguish `approved` (solid emerald), `waiting to be added` (dashed amber), `waiting to end` (dotted coral), and `what-if` projections; right-side rail collapses to `52px` when idle so the graph owns the screen.
- ***Mini Metro*** — distinct geometric actor tokens (`circle`, `diamond`, `hexagon`, `pill`) for color-blind clarity, restrained tactile motion (`180ms` transitions, full `prefers-reduced-motion` support), and synthesized Web Audio micro-SFX with a **remembered mute** (`localStorage` key `derpy_accounts_hud_muted`, toggled with **`M`**).
- ***Citizen Sleeper*** — atmospheric readability, crisp translucent right-hand cards, interactive **Rights Audit** time-travel timeline scrubber (`Space` to play/pause) highlighting affected entities on the canvas, and a live bottom **Sign-In Gate** receipt ticker.

### Discoverability & Accessibility
- Keyboard shortcuts: `1` (Role Admin), `2` (What-If Lab), `3` (Rights Audit), `Enter`/`Space` (activate focused SVG graph node with focus restored across redraws), `L` (switch P44 look), `M` (toggle sound/mute), `Space` (play/pause Audit timeline when focus is not on a button), `Esc` (reset), `?` (shortcut modal).
- Semantic provenance hover & focus card (`entity`, `account_status`, `visible_count`, column treatments, `proposed_by`, `decided_by`, and exact deciding grant IDs/principals on every capability).
- `aria-live="polite"` status announcer, `aria-pressed` state on toggle & graph buttons, `focus-visible` rings, zero `innerHTML` with dynamic data.

## Honest limits / open
- **Read-only static bundle for proposals:** Clicking a What-If move previews exact `accounts.what_if()` outputs (`written: false`), and Role Admin displays every pending `add_member`/`end_member` edge; live write-back (submitting a new four-eyes proposal from the browser) requires hosting inside Derpy Home / Studio's authenticated backend.
- **Pre-computed single-move What-If matrix:** Standalone HTML pre-computes every `principal × group` single join/leave via `accounts.what_if()` so zero fake numbers are ever computed in JS; multi-group combinations need a live Python endpoint.
