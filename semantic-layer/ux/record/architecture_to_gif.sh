#!/bin/bash
# usage: ./architecture_to_gif.sh [fps] [gif width] [colours]   (after node record_architecture.js 10)
# writes out/architecture-hourglass.gif and out/architecture-hourglass.mp4
set -e; cd "$(dirname "$0")"; mkdir -p out
f=${1:-10}; w=${2:-860}; c=${3:-64}; src=frames/arch-${SRC:-1280x720}
ffmpeg -v error -y -framerate $f -i $src/%04d.png -vf "scale=$w:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=$c:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" out/architecture-hourglass.gif
ffmpeg -v error -y -framerate $f -i $src/%04d.png -c:v libx264 -pix_fmt yuv420p -crf 22 -preset slow -movflags +faststart -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" out/architecture-hourglass.mp4
ls -la out/architecture-hourglass.gif out/architecture-hourglass.mp4
