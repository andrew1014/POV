#!/usr/bin/env bash
# POV #021 squirrel canopy — cut at the mid-air break (~10.87 s) + synthesized foley bed.
# Picture: 720x1280 source -> 1080x1920. Audio: birdsong ambience + two leap whooshes + one landing rattle.
# Everything is local and free: noise bursts are synthesised, the ambience is an owned recording.
set -euo pipefail

SRC="E:/APEX/POV/TestVideos/pov021b-squirrel-canopy-leap/final15/render.mp4"
OUT="E:/APEX/POV/Videos/pov_squirrel_canopy_VERT.mp4"
BED="E:/APEX/Tools/assets/english_meadow.mp3"
CUT=10.87
BED_OFFSET=1200

ffmpeg -y -v error \
  -i "$SRC" \
  -ss $BED_OFFSET -t $CUT -i "$BED" \
  -f lavfi -t 1.5 -i "anoisesrc=color=pink:sample_rate=44100:amplitude=0.7" \
  -f lavfi -t 0.7 -i "anoisesrc=color=white:sample_rate=44100:amplitude=0.6" \
  -f lavfi -t 1.2 -i "anoisesrc=color=pink:sample_rate=44100:amplitude=0.7" \
  -filter_complex "\
[0:v]trim=0:$CUT,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos[v];\
[1:a]volume=0.55,afade=t=in:st=0:d=0.8,afade=t=out:st=9.6:d=1.2[a1];\
[2:a]bandpass=f=1300:width_type=h:w=1600,afade=t=in:st=0:d=0.55,afade=t=out:st=0.85:d=0.65,volume=0.55,adelay=2750[a2];\
[3:a]highpass=f=1900,afade=t=out:st=0.2:d=0.5,volume=0.4,adelay=4250[a3];\
[4:a]bandpass=f=1100:width_type=h:w=1800,afade=t=in:st=0:d=0.5,afade=t=out:st=0.7:d=0.5,volume=0.6,adelay=9850[a4];\
[a1][a2][a3][a4]amix=inputs=4:normalize=0:dropout_transition=0[mix];\
[mix]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 24 \
  -c:a aac -b:a 160k -shortest "$OUT"

echo "--- streams ---"
ffprobe -v error -show_entries stream=codec_type,width,height,duration,r_frame_rate -of default=nw=1 "$OUT"
echo "--- loudness ---"
ffmpeg -v error -i "$OUT" -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume" || true
echo "OUT: $OUT"
