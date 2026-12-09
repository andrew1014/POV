#!/usr/bin/env bash
# POV #021 squirrel canopy — v2 audio: birdsong + REAL foley (claws on bark, squirrel chirps).
# No synthetic whooshes. All foley is Freesound CC0 (see Tools/assets/foley/CREDITS.md).
# Windows:
#   811809 JW_Audio "Fingers Scratching, Tree bark, Various Speeds"  -> claw scrabbles
#   494745 mzimny "Squirrel chirping"                                -> single distant chirps
#   846406 NikoletB "Tree Bark - Close Rustling"                     -> light rub on landing
set -euo pipefail

SRC="E:/APEX/POV/TestVideos/pov021b-squirrel-canopy-leap/final15/render.mp4"
OUT="E:/APEX/POV/Videos/pov_squirrel_canopy_VERT.mp4"
BED="E:/APEX/Tools/assets/english_meadow.mp3"
SCR="E:/APEX/Tools/assets/foley/811809_13183432.mp3"
CHI="E:/APEX/Tools/assets/foley/494745_6908415.mp3"
RUB="E:/APEX/Tools/assets/foley/846406_1856262.mp3"
CUT=10.87

ffmpeg -y -v error \
  -i "$SRC" \
  -ss 1200 -t $CUT -i "$BED" \
  -ss 29.0 -t 0.7 -i "$SCR" \
  -ss 30.2 -t 0.7 -i "$SCR" \
  -ss 36.6 -t 0.7 -i "$SCR" \
  -ss 23.0 -t 0.9 -i "$CHI" \
  -ss 32.0 -t 0.9 -i "$CHI" \
  -t 1.8 -i "$RUB" \
  -filter_complex "\
[0:v]trim=0:$CUT,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos[v];\
[1:a]volume=0.55,afade=t=in:st=0:d=0.8,afade=t=out:st=9.6:d=1.2[a1];\
[2:a]volume=18dB,afade=t=in:st=0:d=0.05,afade=t=out:st=0.45:d=0.25,adelay=250[a2];\
[3:a]volume=18dB,afade=t=in:st=0:d=0.05,afade=t=out:st=0.45:d=0.25,adelay=6350[a3];\
[4:a]volume=18dB,afade=t=in:st=0:d=0.05,afade=t=out:st=0.45:d=0.25,adelay=9350[a4];\
[5:a]volume=9dB,afade=t=in:st=0:d=0.1,afade=t=out:st=0.6:d=0.3,adelay=1600[a5];\
[6:a]volume=7dB,afade=t=in:st=0:d=0.1,afade=t=out:st=0.6:d=0.3,adelay=8200[a6];\
[7:a]volume=12dB,afade=t=in:st=0:d=0.08,afade=t=out:st=0.5:d=0.4,adelay=4200[a7];\
[a1][a2][a3][a4][a5][a6][a7]amix=inputs=7:normalize=0:dropout_transition=0[mix];\
[mix]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 24 \
  -c:a aac -b:a 160k -shortest "$OUT"

echo "--- streams ---"
ffprobe -v error -show_entries stream=codec_type,width,height,duration -of default=nw=1 "$OUT"
echo "--- peak ---"
ffmpeg -hide_banner -i "$OUT" -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"
echo "OUT: $OUT"
