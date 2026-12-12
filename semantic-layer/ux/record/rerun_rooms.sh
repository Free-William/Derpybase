#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# One pass that re-takes every clip shown in a work style, after a change to how the rooms look.
# Studio's own clips (rooms_batch.sh) land in out/ for a look before copying; the gallery's recipes that open Studio
# with a ?style= query write straight into docs/images; the Feel and headline videos write out/ as before.
# Usage: ./rerun_rooms.sh [studio] [gallery] [styles] [feel] [videos]   (no argument = all)
set -e; cd "$(dirname "$0")"; ROOT=$(cd ../../.. && pwd)
export NODE_PATH=${NODE_PATH:-/opt/node22/lib/node_modules} PLAYWRIGHT_PATH=${PLAYWRIGHT_PATH:-/opt/node22/lib/node_modules/playwright}
want(){ [ -z "$PARTS" ] || [[ " $PARTS " == *" $1 "* ]]; }
PARTS="$*"
if want studio; then ./rooms_batch.sh; fi
if want gallery; then
  for c in $(python3 -c "import json;c=json.load(open('$ROOT/docs/gallery/record/clips.json'));print(' '.join(k for k,v in c.items() if 'studio.html' in v.get('page','') and 'style=' in v.get('query','')))"); do
    timeout 400 node "$ROOT/docs/gallery/record/record_clip.js" "$c" 2>&1 | tail -1 || echo "FAILED $c"
  done
fi
if want styles; then
  timeout 500 node record_styles.js | tail -1 && ./encode.sh studio-styles 960 10 160 >/dev/null
  QUERY="style=cockpit&adaptlevel=off" timeout 500 node record_loops.js | tail -1 && ./encode.sh loops 960 12 160 >/dev/null
  QUERY="style=storyteller&adaptlevel=off" timeout 500 node record_layers.js | tail -1 && ./encode.sh layers 960 12 160 >/dev/null
fi
if want feel; then for s in themes 8bit session; do timeout 900 node record_feel.js $s | tail -1; done; fi
if want videos; then for s in people task; do timeout 900 node record_adaptive_videos.js $s | tail -1; done; fi
