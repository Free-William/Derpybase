#!/bin/sh
# tools/clip.sh <out-base>: mux <base>.webm (from the play start) with <base>.wav (from the same bar)
# into <base>.mp4 (with sound) and a small silent <base>.gif.
set -e
b=$1
start=$(python3 -c "import json;print(json.load(open('$b.json'))['startAt'])")
secs=$(python3 -c "import json;print(json.load(open('$b.json'))['secs'])")
bar=$(python3 -c "import json;print(json.load(open('$b.json'))['bar'])")
aoff=$(python3 -c "import json;print(json.load(open('$b.json'))['aoff'])")
ffmpeg -loglevel error -y -ss "$start" -t "$secs" -i "$b.webm" -ss "$aoff" -t "$secs" -i "$b.wav" \
  -map 0:v -map 1:a -vf "scale=960:-2" -c:v libx264 -pix_fmt yuv420p -crf 30 -c:a aac -b:a 96k -shortest "$b.mp4"
ffmpeg -loglevel error -y -ss "$start" -t 6 -i "$b.webm" -vf "fps=8,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse" "$b.gif"
rm -f "$b.webm" "$b.json"
ls -la "$b".*
