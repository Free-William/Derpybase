#!/bin/bash
# The same Build session in six work styles, tiled into one synced clip (3 x 2): one conventional, four themed rooms,
# one bonkers. usage: CHROME=/usr/bin/google-chrome ./gallery_rig.sh -> out/studio-rig-gallery.gif and .mp4
set -e; cd "$(dirname "$0")"; mkdir -p out
TAKES=(
  "studio|style=studio|Studio"
  "storyteller|style=storyteller|Storybook"
  "cockpit|style=cockpit|Pilot"
  "pasta|style=pasta|Pasta"
  "tinkerer|style=tinkerer|Workshop"
  "bonkers|style=bonkers|Bonkers"
)
# ONLY="pasta storyteller" re-takes just those; the rest are tiled from their last take
for t in "${TAKES[@]}"; do IFS='|' read -r tag q label <<< "$t"; if [ -z "$ONLY" ] || [[ " $ONLY " == *" $tag "* ]]; then QUERY="$q" TAG="$tag" LABEL="$label" node record_rig_gallery.js; fi; done
in=(); f=""; i=0
for t in "${TAKES[@]}"; do IFS='|' read -r tag q label <<< "$t"; in+=(-f concat -safe 0 -i "frames/rig-$tag/list.txt"); f+="[$i]fps=10,scale=640:400:flags=lanczos,setpts=PTS-STARTPTS[v$i];"; i=$((i+1)); done
L="0_0|640_0|1280_0|0_400|640_400|1280_400"
ffmpeg -v error -y "${in[@]}" -filter_complex "${f}[v0][v1][v2][v3][v4][v5]xstack=inputs=6:layout=$L:shortest=1,split[a][b];[a]palettegen=max_colors=192:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" out/studio-rig-gallery.gif
ffmpeg -v error -y "${in[@]}" -filter_complex "${f}[v0][v1][v2][v3][v4][v5]xstack=inputs=6:layout=$L:shortest=1" -c:v libx264 -pix_fmt yuv420p -crf 22 -preset slow -movflags +faststart out/studio-rig-gallery.mp4
ls -la out/studio-rig-gallery.gif out/studio-rig-gallery.mp4
