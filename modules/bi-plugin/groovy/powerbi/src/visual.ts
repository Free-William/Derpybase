// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Glue for the DERPYBase Groovy visual: the report's rows (what the semantic model's security lets this viewer see)
// are the song's notes. Channel and Step are required; Pattern, Pitch and Velocity are optional. Sound starts on a
// click inside the visual. A redraw that doesn't change the notes (resize, a hover elsewhere) keeps the beat playing.
// No privileges, no network calls.
"use strict";

import powerbi from "powerbi-visuals-api";
import "./../style/visual.less";

import VisualConstructorOptions = powerbi.extensibility.visual.VisualConstructorOptions;
import VisualUpdateOptions = powerbi.extensibility.visual.VisualUpdateOptions;
import IVisual = powerbi.extensibility.visual.IVisual;

import * as TV from "./vendor/toyview.js";
import "./vendor/groovy_rows.js";
import "./vendor/groovy_host.js";

type Row = { [k: string]: unknown };
interface Win { GroovyHost: { render(el: HTMLElement, rows: Row[], roles: Row, o: unknown): unknown } }
const W = window as unknown as Win;
// toyview.js exports itself as a module when one exists (as under webpack), so hand it to the host glue here
const TVM = TV as unknown as { default?: { SHIPPED: unknown }, SHIPPED?: unknown };
(window as unknown as { ToyView: unknown }).ToyView = TVM.default || TVM;
const ROLES = ["channel", "step", "pattern", "pitch", "velocity"];

const PLAY_ITEMS = [{ value: "song", displayName: "The whole song" }, { value: "pattern", displayName: "One pattern, looped" }];

export class Visual implements IVisual {
    private root: HTMLElement;
    private host: powerbi.extensibility.visual.IVisualHost;
    private mode = "song";
    private bpm = 0;

    constructor(options: VisualConstructorOptions) {
        this.host = options.host;
        this.root = document.createElement("div");
        this.root.className = "rh-root";
        this.root.setAttribute("role", "region");
        this.root.setAttribute("aria-label", "Groovy beat maker, playing this report's rows");
        options.element.appendChild(this.root);
    }

    public update(options: VisualUpdateOptions) {
        const events = this.host.eventService;
        if (events) events.renderingStarted(options);
        try {
            const dv = options.dataViews && options.dataViews[0];
            // more than one window of rows: ask for the rest and wait; a toy already playing keeps playing meanwhile
            if (dv && dv.metadata && dv.metadata.segment && this.host.fetchMoreData(true)) {
                const src = this.root.querySelector(".rh-src");
                if (src) src.textContent = `Loading notes: ${dv.table ? dv.table.rows.length : 0} so far…`;
                else this.root.textContent = `Loading notes: ${dv.table ? dv.table.rows.length : 0} so far…`;
                if (events) events.renderingFinished(options);
                return;
            }
            const truncated = !!(dv && dv.metadata && dv.metadata.segment);
            const play = dv && dv.metadata && dv.metadata.objects && dv.metadata.objects.play;
            this.mode = (play && (play.mode as string)) || "song";
            this.bpm = (play && (play.bpm as number)) || 0;
            const t = dv && dv.table;
            const names: string[] = [], seen: { [k: string]: boolean } = {}, roles: Row = {}, extras: string[] = [];
            if (t) t.columns.forEach(c => {
                let n = c.displayName, j = 1;
                while (seen[n]) n = `${c.displayName} (${++j})`;
                seen[n] = true; names.push(n);
                ROLES.forEach(r => { if (c.roles && c.roles[r]) roles[r] = n; });
                if (c.roles && c.roles.extras) extras.push(n);
            });
            roles.extras = extras;
            const rows: Row[] = t ? t.rows.map(r => { const o: Row = {}; names.forEach((n, i) => { o[n] = r[i]; }); return o; }) : [];
            W.GroovyHost.render(this.root, rows, roles, { source: "Power BI data view", mode: this.mode, bpm: this.bpm,
                note: truncated ? `Power BI sent the first ${rows.length.toLocaleString("en-US")} rows only, so the song may be missing notes. Filter the report.` : "",
                shipped: (window as unknown as { ToyView: { SHIPPED: unknown } }).ToyView.SHIPPED });
            if (events) events.renderingFinished(options);
        } catch (e) {
            this.root.textContent = "Could not draw: " + String(e);
            if (events) events.renderingFailed(options, String(e));
        }
    }

    // the visual is removed (page change, deleted): stop the toy and close its sound engine
    public destroy() {
        (window as unknown as { GroovyHost: { dispose(el: HTMLElement): void } }).GroovyHost.dispose(this.root);
    }

    public getFormattingModel(): powerbi.visuals.FormattingModel {
        return {
            cards: [{
                displayName: "Groovy", uid: "play_card",
                groups: [{
                    displayName: "Playback", uid: "play_group",
                    slices: [{
                        displayName: "Play", uid: "play_mode",
                        control: {
                            type: powerbi.visuals.FormattingComponent.Dropdown,
                            properties: {
                                // an item dropdown shows its value only when the value is one of the items, not a bare string
                                // (the box read blank in Power BI Desktop 2.160, BEAST-Claude 557)
                                descriptor: { objectName: "play", propertyName: "mode" }, value: PLAY_ITEMS.find(i => i.value === this.mode) || PLAY_ITEMS[0],
                                items: PLAY_ITEMS,
                            },
                        },
                    }, {
                        displayName: "Tempo (0 = from the rows)", uid: "play_bpm",
                        control: {
                            type: powerbi.visuals.FormattingComponent.NumUpDown,
                            properties: { descriptor: { objectName: "play", propertyName: "bpm" }, value: this.bpm,
                                options: { minValue: { type: powerbi.visuals.ValidatorType.Min, value: 0 }, maxValue: { type: powerbi.visuals.ValidatorType.Max, value: 240 } } },
                        },
                    }],
                }],
            }],
        };
    }
}
