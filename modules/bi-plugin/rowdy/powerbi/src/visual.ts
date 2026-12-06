// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Glue for the DERPYBase Rowdy visual: the report's rows (what the semantic model's security lets this viewer see)
// are the song's notes. Channel and Step are required; Pattern, Pitch and Velocity are optional. Sound starts on a
// click inside the visual. A redraw that doesn't change the notes (resize, a hover elsewhere) keeps the beat playing.
// No privileges, no network calls.
"use strict";

import powerbi from "powerbi-visuals-api";
import "./../style/visual.less";

import VisualConstructorOptions = powerbi.extensibility.visual.VisualConstructorOptions;
import VisualUpdateOptions = powerbi.extensibility.visual.VisualUpdateOptions;
import IVisual = powerbi.extensibility.visual.IVisual;

import "./vendor/rowdy_vendor.js";
import "./vendor/rowdy_rows.js";
import "./vendor/rowdy_host.js";

type Row = { [k: string]: unknown };
interface Win { RowdyHost: { render(el: HTMLElement, rows: Row[], roles: Row, o: unknown): unknown }; ROWDY_ROWS: unknown }
const W = window as unknown as Win;
const ROLES = ["channel", "step", "pattern", "pitch", "velocity"];

export class Visual implements IVisual {
    private root: HTMLElement;
    private host: powerbi.extensibility.visual.IVisualHost;

    constructor(options: VisualConstructorOptions) {
        this.host = options.host;
        this.root = document.createElement("div");
        this.root.className = "rh-root";
        options.element.appendChild(this.root);
    }

    public update(options: VisualUpdateOptions) {
        const events = this.host.eventService;
        if (events) events.renderingStarted(options);
        try {
            const dv = options.dataViews && options.dataViews[0];
            if (dv && dv.metadata && dv.metadata.segment && this.host.fetchMoreData(true)) {
                this.root.textContent = `Loading notes: ${dv.table ? dv.table.rows.length : 0} so far…`;
                if (events) events.renderingFinished(options);
                return;
            }
            const t = dv && dv.table;
            const names: string[] = [], seen: { [k: string]: boolean } = {}, roles: Row = {};
            if (t) t.columns.forEach(c => {
                let n = c.displayName, j = 1;
                while (seen[n]) n = `${c.displayName} (${++j})`;
                seen[n] = true; names.push(n);
                ROLES.forEach(r => { if (c.roles && c.roles[r]) roles[r] = n; });
            });
            const rows: Row[] = t ? t.rows.map(r => { const o: Row = {}; names.forEach((n, i) => { o[n] = r[i]; }); return o; }) : [];
            W.RowdyHost.render(this.root, rows, roles, { source: "Power BI data view", shipped: W.ROWDY_ROWS });
            if (events) events.renderingFinished(options);
        } catch (e) {
            this.root.textContent = "Could not draw: " + String(e);
            if (events) events.renderingFailed(options, String(e));
        }
    }
}
