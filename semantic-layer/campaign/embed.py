# SPDX-License-Identifier: Apache-2.0
"""Build studio-campaign.html: campaign.py's payload embedded into app.html (one self-contained page)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "semantic-layer", "ux", "pagekit"))
import pagekit  # noqa: E402
sys.path.insert(0, HERE)
import campaign  # noqa: E402

page = pagekit.write_data(os.path.join(HERE, "app.html"), os.path.join(HERE, "studio-campaign.html"),
                          campaign.payload(), marker="/*MODEL*/", ensure_ascii=False)
print("studio-campaign.html", len(page), "bytes")
