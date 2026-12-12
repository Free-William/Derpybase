// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Glue for the DERPYBase hybrids visual: the report's claim-level rows (what the semantic model's security lets this
// viewer see) go to Studio's hybrid cards, drawn exactly as Studio draws them. The card is chosen in the format pane.
// No privileges, no network calls.
"use strict";

import powerbi from "powerbi-visuals-api";
import "./../style/visual.less";

import VisualConstructorOptions = powerbi.extensibility.visual.VisualConstructorOptions;
import VisualUpdateOptions = powerbi.extensibility.visual.VisualUpdateOptions;
import IVisual = powerbi.extensibility.visual.IVisual;

import "./vendor/ui_core.js";
import "./vendor/hybrid_kit.js";
import "./vendor/hybrid_entries.js";
import "./vendor/flow_core.js";
import "./vendor/flow_view.js";
import "./vendor/flow_rows.js";
import "./vendor/recipe_rows.js";
import "./vendor/hybrids_view.js";

type Row = { [k: string]: unknown };
interface Win { DerpyHybridsView: { draw(el: HTMLElement, rows: Row[], given: Row, pick: string | undefined, o: unknown): unknown }; __derpy: unknown }
const W = window as unknown as Win;

export class Visual implements IVisual {
    private root: HTMLElement;
    private host: powerbi.extensibility.visual.IVisualHost;
    private card = "";
    private selection: powerbi.extensibility.ISelectionManager;

    constructor(options: VisualConstructorOptions) {
        this.host = options.host;
        this.selection = this.host.createSelectionManager();
        this.root = document.createElement("div");
        this.root.style.height = "100%";
        options.element.appendChild(this.root);
    }

    public update(options: VisualUpdateOptions) {
        const events = this.host.eventService;
        if (events) events.renderingStarted(options);
        try {
            const dv = options.dataViews && options.dataViews[0];
            // more than one window of rows: ask for the rest and draw once they are all here
            if (dv && dv.metadata && dv.metadata.segment && this.host.fetchMoreData(true)) {
                this.root.textContent = `Loading rows: ${dv.table ? dv.table.rows.length : 0} so far…`;
                if (events) events.renderingFinished(options);
                return;
            }
            const view = dv && dv.metadata && dv.metadata.objects && dv.metadata.objects.view;
            this.card = (view && (view.card as string)) || "";
            const t = dv && dv.table;
            const names: string[] = [], seen: { [k: string]: boolean } = {};
            const given: Row = {};
            if (t) t.columns.forEach(c => {
                let n = c.displayName, j = 1;
                while (seen[n]) n = `${c.displayName} (${++j})`;
                seen[n] = true; names.push(n);
                if (c.roles && c.roles.member) given.member = n;
                if (c.roles && c.roles.date) given.service_date = n;
                if (c.roles && c.roles.paid) given.paid = n;
            });
            const rows: Row[] = t ? t.rows.map(r => { const o: Row = {}; names.forEach((n, i) => { o[n] = r[i]; }); return o; }) : [];
            const truncated = !!(dv && dv.metadata && dv.metadata.segment);
            W.__derpy = W.DerpyHybridsView.draw(this.root, rows, given, this.card || undefined, {
                picker: false, source: "Power BI data view",
                // a pick in a flow (a node, a band, a dot) selects the rows of the members it means, so the report's
                // other visuals cross-filter to them
                onSelect: (p: { members: string[] }) => this.select(t, names, p),
                extraNotes: truncated ? [`Power BI sent the first ${rows.length} rows only; the cards may be missing claims. Filter the report.`] : [],
            });
            if (events) events.renderingFinished(options);
        } catch (e) {
            this.root.textContent = "Could not draw: " + String(e);
            if (events) events.renderingFailed(options, String(e));
        }
    }

    private select(t: powerbi.DataViewTable | undefined, names: string[], p: { members: string[] }) {
        const drawn = W.__derpy as { roles?: { member?: string } } | undefined;
        const col = names.indexOf((drawn && drawn.roles && drawn.roles.member) || "");
        if (!t || col < 0 || !p) return;
        const want: { [k: string]: boolean } = {};
        p.members.forEach(m => { want[m] = true; });
        const ids = t.rows.map((r, i) => want[String(r[col])] ? this.host.createSelectionIdBuilder().withTable(t, i).createSelectionId() : null)
            .filter(x => x !== null) as powerbi.visuals.ISelectionId[];
        (window as unknown as { __derpySelected: unknown }).__derpySelected = { members: p.members, rows: ids.length };
        // the whole set every time (never a toggle), so a ctrl-click means the same thing as in Tableau
        if (ids.length) this.selection.select(ids, false); else this.selection.clear();
    }

    public getFormattingModel(): powerbi.visuals.FormattingModel {
        return {
            cards: [{
                displayName: "DERPYBase", uid: "view_card",
                groups: [{
                    displayName: "Hybrid", uid: "view_group",
                    slices: [{
                        displayName: "Card", uid: "view_hybrid",
                        control: {
                            type: powerbi.visuals.FormattingComponent.Dropdown,
                            properties: { descriptor: { objectName: "view", propertyName: "card" }, value: this.card },
                        },
                    }],
                }],
            }],
        };
    }
}
