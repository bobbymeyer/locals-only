#!/bin/bash
# Phase 9: builds the Instagram files in social/ from a scripted browser recording.
#   scripts/make_social.sh [--record]   (--record re-records the footage first; otherwise reuses social/work/raw.webm)
set -euo pipefail
cd "$(dirname "$0")/.."
W=social/work; O=social
[ "${1:-}" = "--record" ] || [ ! -f $W/raw.webm ] && node scripts/record_social.mjs
node scripts/make_social_bg.mjs $W
START=${SOCIAL_START:-20}; LEN=${SOCIAL_LEN:-30}
# footage at an integer 3x of the 320x240 game: 960x720, 30 fps
ffmpeg -y -loglevel error -ss $START -t $LEN -i $W/raw.webm -vf "fps=30,scale=960:720:flags=neighbor" -an -c:v libx264 -pix_fmt yuv420p -crf 16 $W/clip.mp4
# muted cut: branded background, footage centred
ffmpeg -y -loglevel error -loop 1 -framerate 30 -i $W/bg-reel.png -i $W/clip.mp4 -filter_complex "[0][1]overlay=60:(H-h)/2:shortest=1,format=yuv420p" -r 30 -an -c:v libx264 -crf 18 $O/reel-muted.mp4
# Reel with the level music, faded in and out
ffmpeg -y -loglevel error -i $O/reel-muted.mp4 -stream_loop -1 -i audio/ojai.ogg -t $LEN -af "afade=t=in:d=0.5,afade=t=out:st=$((LEN-2)):d=2" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -ar 44100 -shortest $O/reel.mp4
# stills: 4:5 and 1:1 (key content in the middle 1080x1080 square of the 4:5 too)
ffmpeg -y -loglevel error -i $W/bg-4x5.png -i $W/still-play021.png -filter_complex "[1]scale=960:720:flags=neighbor[f];[0][f]overlay=60:(H-h)/2" -frames:v 1 $O/post-4x5.png
ffmpeg -y -loglevel error -i $W/bg-square.png -i $W/still-play039.png -filter_complex "[1]scale=960:720:flags=neighbor[f];[0][f]overlay=60:(H-h)/2" -frames:v 1 $O/post-square.png
echo built
