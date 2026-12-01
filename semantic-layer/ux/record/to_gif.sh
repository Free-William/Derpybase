#!/bin/bash
# usage: ./to_gif.sh scene [width] [fps]   (after node record.js scene; writes out/scene.gif and out/scene.mp4)
mkdir -p out; n=$1; w=${2:-860}; f=${3:-8}; x=${4:-0}
read path start end < <(python3 -c "import json;d=json.load(open('vid/$n.json'));print(d['path'],d['start']+$x,d['end'])")
# palette size: 5th argument or PALN (default 128); PALMODE and DITHER as in PR 8
ffmpeg -v error -y -ss $start -to $end -i "$path" -vf "fps=$f,scale=$w:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=${5:-${PALN:-128}}:stats_mode=${PALMODE:-diff}[p];[b][p]paletteuse=dither=${DITHER:-bayer:bayer_scale=4}:diff_mode=rectangle" out/$n.gif
ffmpeg -v error -y -ss $start -to $end -i "$path" -c:v libx264 -pix_fmt yuv420p -crf 26 -preset slow -movflags +faststart -vf "scale=1280:-2" out/$n.mp4
ls -la out/$n.gif out/$n.mp4
