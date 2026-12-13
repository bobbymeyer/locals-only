#!/bin/bash
# Phase 9 check: ffprobe confirms size, frame rate and codec of each social file, audio present in the Reel, absent in the muted cut.
cd "$(dirname "$0")/.."; fail=0
q() { ffprobe -v error -select_streams $1 -show_entries stream=$2 -of csv=p=0 "$3"; }
ok() { if [ "$2" = "$3" ]; then echo "  ok    $1 = $2"; else echo "  FAIL  $1: got '$2' want '$3'"; fail=1; fi; }
for f in reel reel-muted; do
  p=social/$f.mp4
  ok "$f codec" "$(q v:0 codec_name $p)" h264
  ok "$f size" "$(q v:0 width,height $p)" 1080,1920
  ok "$f fps" "$(q v:0 r_frame_rate $p)" 30/1
done
ok "reel audio" "$(q a codec_name social/reel.mp4)" aac
ok "muted audio streams" "$(q a codec_name social/reel-muted.mp4)" ""
ok "4x5 size" "$(q v:0 width,height social/post-4x5.png)" 1080,1350
ok "square size" "$(q v:0 width,height social/post-square.png)" 1080,1080
[ -s docs/social.md ] && grep -q "AI label" docs/social.md && grep -q "Caption draft" docs/social.md && echo "  ok    caption and AI label note" || { echo "  FAIL  docs/social.md"; fail=1; }
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 social/reel.mp4); echo "  reel duration $d"
exit $fail
