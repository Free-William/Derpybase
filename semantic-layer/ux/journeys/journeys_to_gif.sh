#!/bin/bash
# usage: ./journeys_to_gif.sh [width] [fps] [colours]   (after node record_journeys.js; writes out/patient-journeys.gif and .mp4)
set -e
cd "$(dirname "$0")"; mkdir -p out; w=${1:-860}; f=${2:-12}; c=${3:-72}
ffmpeg -v error -y -framerate $f -i frames/%04d.png -vf "scale=$w:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=$c:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" out/patient-journeys.gif
ffmpeg -v error -y -framerate $f -i frames/%04d.png -c:v libx264 -pix_fmt yuv420p -crf 24 -preset slow -movflags +faststart -vf "scale=1280:-2" out/patient-journeys.mp4
ls -la out/
