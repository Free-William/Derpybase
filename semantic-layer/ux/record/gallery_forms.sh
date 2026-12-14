#!/bin/bash
# Records the same Build session in six interface setups and tiles them into one synced clip (3 x 2).
# usage: CHROME=/usr/bin/google-chrome ./gallery_forms.sh   -> out/studio-forms-gallery.gif and .mp4
set -e; cd "$(dirname "$0")"; mkdir -p out
TAKES=(
  "studio|style=studio|Studio as it ships"
  "cockpit|style=cockpit|Cockpit: cut corners, blocks, action strip, locks"
  "nightowl|style=nightowl|Night owl: glass, tilt, ring + next steps"
  "playful|style=playful|Playful: raised, tilting cards, ring + next steps"
  "storyteller|style=storyteller|Storyteller: drawn by hand, guide steps"
  "tiles|form.menu=tiles&form.box=curved&form.depth=lift&form.lean=pull|Tiles: curves, lift, next steps pulled in"
)
for t in "${TAKES[@]}"; do IFS='|' read -r tag q label <<< "$t"; QUERY="$q" TAG="$tag" LABEL="$label" node record_forms_gallery.js; done
in=(); f=""; i=0
for t in "${TAKES[@]}"; do IFS='|' read -r tag q label <<< "$t"; in+=(-f concat -safe 0 -i "frames/gallery-$tag/list.txt"); f+="[$i]fps=10,scale=640:400:flags=lanczos,setpts=PTS-STARTPTS[v$i];"; i=$((i+1)); done
L="0_0|640_0|1280_0|0_400|640_400|1280_400"
ffmpeg -v error -y "${in[@]}" -filter_complex "${f}[v0][v1][v2][v3][v4][v5]xstack=inputs=6:layout=$L:shortest=1,split[a][b];[a]palettegen=max_colors=192:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" out/studio-forms-gallery.gif
ffmpeg -v error -y "${in[@]}" -filter_complex "${f}[v0][v1][v2][v3][v4][v5]xstack=inputs=6:layout=$L:shortest=1" -c:v libx264 -pix_fmt yuv420p -crf 22 -preset slow -movflags +faststart out/studio-forms-gallery.mp4
ls -la out/studio-forms-gallery.gif out/studio-forms-gallery.mp4
