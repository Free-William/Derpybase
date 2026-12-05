#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# usage: ./shrink_feel.sh name out.mp4     (after `node record_feel.js name`)
# Makes the copy that goes in the repository from out/feel-<name>.mp4: 720p, a smaller video stream, and the
# soundtrack raised only until its loudest cue peaks at -20 dB: the sounds are meant to be muted, and stay so in a file.
set -e; cd "$(dirname "$0")"
src=out/feel-$1.mp4
peak=$(ffmpeg -hide_banner -i "$src" -af volumedetect -vn -f null - 2>&1 | sed -n 's/.*max_volume: \(-\?[0-9.]*\) dB.*/\1/p')
gain=$(awk -v p="$peak" 'BEGIN{g=-20-p; if(g<0)g=0; if(g>24)g=24; print g}')
ffmpeg -v error -y -i "$src" -vf "scale=-2:720:flags=lanczos,fps=${FPS:-20}" -c:v libx264 -pix_fmt yuv420p -crf ${CRF:-30} -preset veryslow -tune animation \
  -af "volume=${gain}dB" -c:a aac -b:a 64k -ac 1 -movflags +faststart "$2"
echo "$1: peak $peak dB, gain +$gain dB, $(du -k "$2" | cut -f1) KB"
