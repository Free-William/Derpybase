# Campaign Studio: a level-up advisor on a semantic layer (DRAFT)

The second DERPYBase Studio example. A semantic layer over one tabletop campaign's history plus the SRD 5.2.1 rules: the AI builds a level-up dashboard in front of you, you pick, and the pick reaches the character sheet through the gate as a proposal the GM approves. Design: [`docs/25-studio-campaign.md`](../../docs/25-studio-campaign.md).

```
cd semantic-layer/campaign
python campaign.py > campaign_store.json   # the store and expected rankings
python embed.py                             # -> studio-campaign.html (one self-contained page)
python test_campaign.py                     # 20 witness checks, two on the reference kernel
python kernel_bridge.py                     # the level-up through kernel/'s real gate
node check_page.js                          # optional, needs Playwright: page ranking == campaign.py
```

To rebuild `srd_subset.json`, unpack the npm package `@opencharacter/5e-srd-5.2` and run `python srd_extract.py /path/to/package > srd_subset.json` (needs PyYAML).

**Status:** DRAFT, proposed. Built by a Claude session on 2026-11-30 in a Claude Code cloud container, not the team's sandbox. Not reviewed. The campaign is invented. Rules text comes only from the SRD 5.2.1.

This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
