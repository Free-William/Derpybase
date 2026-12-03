#!/bin/bash
# usage: ./encode.sh name [width] [fps] [colours] [out-name]    (after a capture.js recording; writes out/<out-name>.gif and .mp4)
# CROP=w:h:x:y (or the crop.txt a recorder wrote with cropTo) keeps one region, so its text stays readable on a phone.
# width 0 means no scaling (1:1 pixels).
# Lossless frames in, so no dither noise is needed on flat UI: DITHER defaults to none. Use DITHER=sierra2_4a for gradients.
set -e; cd "$(dirname "$0")"; mkdir -p out
n=$1; [ -z "$CROP" ] && [ -f frames/$n/crop.txt ] && CROP=$(cat frames/$n/crop.txt); w=${2:-800}; f=${3:-10}; SC="scale=$w:-1:flags=lanczos,"; [ "$w" = 0 ] && SC=""; c=${4:-96}; o=${5:-$n}
ffmpeg -v error -y -f concat -safe 0 -i frames/$n/list.txt -vf "fps=$f,${CROP:+crop=$CROP,}${SC}split[a][b];[a]palettegen=max_colors=$c:stats_mode=${PALMODE:-diff}[p];[b][p]paletteuse=dither=${DITHER:-none}:diff_mode=rectangle" out/$o.gif
ffmpeg -v error -y -f concat -safe 0 -i frames/$n/list.txt -vf "fps=30,${CROP:+crop=$CROP,}scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -pix_fmt yuv420p -crf 22 -preset slow -movflags +faststart out/$o.mp4
ls -la out/$o.gif out/$o.mp4
