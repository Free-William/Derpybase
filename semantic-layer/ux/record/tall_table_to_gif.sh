#!/bin/bash
# usage: ./tall_table_to_gif.sh [fps] [gif width] [colours]   (after node record_tall_table.js all 10)
# writes out/tall-table-<scene>.gif and .mp4 for tower, bags and cards
set -e; cd "$(dirname "$0")"; mkdir -p out
f=${1:-10}; w=${2:-960}; c=${3:-96}
for sc in tower bags cards; do
  src=frames/tall-$sc
  ffmpeg -v error -y -framerate $f -i $src/%04d.png -vf "scale=$w:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=$c:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" out/tall-table-$sc.gif
  ffmpeg -v error -y -framerate $f -i $src/%04d.png -c:v libx264 -pix_fmt yuv420p -crf 22 -preset slow -movflags +faststart out/tall-table-$sc.mp4
done
ls -la out/tall-table-*
