// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Glue for the Power BI custom visual: the table data view the report hands over goes to the plugin core, which
// draws it with Studio's engine. The semantic model's own security (row-level security, object-level security, the
// viewer's permissions) decides which rows arrive; the visual asks for no privileges and makes no network calls.
"use strict";

import powerbi from "powerbi-visuals-api";
import "./../style/visual.less";

import VisualConstructorOptions = powerbi.extensibility.visual.VisualConstructorOptions;
import VisualUpdateOptions = powerbi.extensibility.visual.VisualUpdateOptions;
import IVisual = powerbi.extensibility.visual.IVisual;

import "./vendor/engines_data.js";   // the engine room (semantic-layer/ux/engines): probes, WebAssembly, GPU dots, panel
import "./vendor/engines.js";
import "./vendor/marks.js";
import "./vendor/panel.js";
import * as DV from "./vendor/viz.js";
import * as P from "./vendor/plugin_core.js";

export class Visual implements IVisual {
    private root: HTMLElement;
    private host: powerbi.extensibility.visual.IVisualHost;
    private mark = "auto";

    constructor(options: VisualConstructorOptions) {
        this.host = options.host;
        this.root = document.createElement("div");
        this.root.className = "dp-root";
        options.element.appendChild(this.root);
    }

    public update(options: VisualUpdateOptions) {
        const events = this.host.eventService;
        if (events) events.renderingStarted(options);
        try {
            const dv = options.dataViews && options.dataViews[0];
            // more than one window of rows: ask Power BI for the rest (segments arrive combined) and draw once
            // they're all here. If it refuses (its memory limit), the core says the data was cut off.
            if (dv && dv.metadata && dv.metadata.segment && this.host.fetchMoreData(true)) {
                this.root.textContent = `Loading rows: ${dv.table ? dv.table.rows.length : 0} so far…`;
                if (events) events.renderingFinished(options);
                return;
            }
            const view = dv && dv.metadata && dv.metadata.objects && dv.metadata.objects.view;
            this.mark = (view && (view.mark as string)) || "auto";
            const { rows, mapping } = P.fromPowerBI(dv);
            const out = P.draw(DV, this.root, rows, mapping, {
                mark: this.mark === "auto" ? undefined : this.mark,
                width: options.viewport.width - 16, height: Math.max(160, options.viewport.height - 48),
            });
            (window as unknown as { __derpy: unknown }).__derpy = out;
            if (events) events.renderingFinished(options);
        } catch (e) {
            this.root.textContent = "Could not draw: " + String(e);
            if (events) events.renderingFailed(options, String(e));
        }
    }

    // the format pane: one card, the view (automatic picks a line over time and bars otherwise)
    public getFormattingModel(): powerbi.visuals.FormattingModel {
        return {
            cards: [{
                displayName: "DERPYBase", uid: "view_card",
                groups: [{
                    displayName: "View", uid: "view_group",
                    slices: [{
                        displayName: "Chart", uid: "view_mark",
                        control: {
                            type: powerbi.visuals.FormattingComponent.Dropdown,
                            properties: { descriptor: { objectName: "view", propertyName: "mark" }, value: this.mark },
                        },
                    }],
                }],
            }],
        };
    }
}
