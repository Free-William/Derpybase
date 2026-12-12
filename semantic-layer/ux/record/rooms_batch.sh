#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Re-takes Studio's clips, each in the work style (room) the gallery gives it, from the recorders beside this file.
# One line per clip: frames name | recorder and scene | style | window (blank = the recorder's own) | encode args | output name
# ONLY="studio-map flows" re-takes just those. Writes out/<output>.gif/.mp4; copy into docs/images by hand after a look.
set -e; cd "$(dirname "$0")"
TAKES=(
  "studio-slicers|record_dash.js|ledger||900 10 128|studio-slicers"
  "studio-crosstab|record_crosstab.js|cockpit||900 10 128|studio-crosstab"
  "studio-map|record_map.js|nightowl||900 10 128|studio-map"
  "ai-builds|record.js ai-builds|presenter|1280x800|900 8 96|semantic-motion-ai-builds"
  "hover-links|record.js hover-links|pasta|1440x900|900 10 128|semantic-motion-hover-links"
  "tooltips|record.js tooltips|learner|1440x900|900 10 128|semantic-motion-tooltips"
  "studio-snap|record_snap.js|learner|1440x900|900 12 128|studio-snap"
  "studio-links|record_links.js|tinkerer|1440x900|900 12 128|studio-links"
  "studio-pull|record_pull.js|nightowl||900 12 128|studio-pull"
  "flows|record_flows.js|playful||960 12 160|flows"
  "studio-adapt|record_adapt.js|studio||960 10 128|studio-adapt"
  "studio-source|record_source.js|pasta|1440x900|960 10 128|studio-source"
  "adapt-task-shape|record_adapt_more.js task-shape|nightowl||960 10 160|adapt-task-shape"
  "adapt-refused|record_adapt_more.js refused|ledger||960 10 160|adapt-refused"
)
for t in "${TAKES[@]}"; do IFS='|' read -r name rec style win enc out <<< "$t"
  if [ -n "$ONLY" ] && [[ " $ONLY " != *" $name "* ]]; then continue; fi
  VW=""; VH=""; if [ -n "$win" ]; then VW=${win%x*}; VH=${win#*x}; fi
  echo "== $name in $style"
  VW=$VW VH=$VH QUERY="style=$style&adaptlevel=off" ADAPT_AT=${ADAPT_AT:-3500} timeout 400 node $rec 2>&1 | tail -2 || echo "FAILED $name"
  ./encode.sh $name $enc $out >/dev/null 2>&1 || echo "encode failed $name"
done
