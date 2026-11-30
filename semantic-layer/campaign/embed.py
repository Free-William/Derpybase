# SPDX-License-Identifier: Apache-2.0
"""Build studio-campaign.html: campaign.py's payload embedded into app.html (one self-contained page)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import campaign  # noqa: E402

model = json.dumps(campaign.payload(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
page = open(os.path.join(HERE, "app.html"), encoding="utf-8").read().replace("/*MODEL*/", model)
open(os.path.join(HERE, "studio-campaign.html"), "w", encoding="utf-8").write(page)
print("studio-campaign.html", len(page), "bytes")
