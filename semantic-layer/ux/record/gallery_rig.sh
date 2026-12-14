#!/bin/bash
# The same Build session in six work styles, tiled into one synced clip (3 x 2): one conventional, four themed rooms,
# one bonkers. usage: CHROME=/usr/bin/google-chrome ./gallery_rig.sh -> out/studio-rig-gallery.gif and .mp4
set -e; cd "$(dirname "$0")"; mkdir -p out
TAKES=(
  "studio|style=studio|Studio|list menu · card on hover · deep lift"
  "storyteller|style=storyteller|Storybook|fan of cards · margin notes · fields right"
  "cockpit|style=cockpit|Pilot|pie wheel · heads-up lock · tools beside"
  "pasta|style=pasta|Pasta|type-to-order · spotlight · sentence below"
  "tinkerer|style=tinkerer|Workshop|tiles · inspector · fields right"
  "bonkers|style=bonkers|Bonkers|ring orbit · bubble + sparkles · flipped"
)
# ONLY="pasta storyteller" re-takes just those; the rest are tiled from their last take
for t in "${TAKES[@]}"; do IFS='|' read -r tag q label sub <<< "$t"; if [ -z "$ONLY" ] || [[ " $ONLY " == *" $tag "* ]]; then QUERY="$q" TAG="$tag" LABEL="$label" SUB="$sub" node record_rig_gallery.js; fi; done
in=(); f=""; i=0
for t in "${TAKES[@]}"; do IFS='|' read -r tag q label sub <<< "$t"; in+=(-f concat -safe 0 -i "frames/rig-$tag/list.txt"); f+="[$i]fps=10,scale=640:400:flags=lanczos,setpts=PTS-STARTPTS[v$i];"; i=$((i+1)); done
L="0_0|640_0|1280_0|0_400|640_400|1280_400"
ffmpeg -v error -y "${in[@]}" -filter_complex "${f}[v0][v1][v2][v3][v4][v5]xstack=inputs=6:layout=$L:shortest=1,split[a][b];[a]palettegen=max_colors=192:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" out/studio-rig-gallery.gif
ffmpeg -v error -y "${in[@]}" -filter_complex "${f}[v0][v1][v2][v3][v4][v5]xstack=inputs=6:layout=$L:shortest=1" -c:v libx264 -pix_fmt yuv420p -crf 22 -preset slow -movflags +faststart out/studio-rig-gallery.mp4
ls -la out/studio-rig-gallery.gif out/studio-rig-gallery.mp4
