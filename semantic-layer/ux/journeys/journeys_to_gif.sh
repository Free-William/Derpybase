#!/bin/bash
# usage: ./journeys_to_gif.sh [width] [fps] [colours]   (after node record_journeys.js; writes out/patient-journeys.gif and .mp4)
# The phone clip: NAME=patient-journeys-phone FRAMES=frames-phone ./journeys_to_gif.sh 360 12 64   (after node record_phone.js)
set -e
cd "$(dirname "$0")"; mkdir -p out; w=${1:-860}; f=${2:-12}; c=${3:-72}; n=${NAME:-patient-journeys}; fr=${FRAMES:-frames}
ffmpeg -v error -y -framerate $f -i $fr/%04d.png -vf "scale=$w:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=$c:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" out/$n.gif
ffmpeg -v error -y -framerate $f -i $fr/%04d.png -c:v libx264 -pix_fmt yuv420p -crf 24 -preset slow -movflags +faststart -vf "scale='min(1280,iw)':-2" out/$n.mp4
ls -la out/
