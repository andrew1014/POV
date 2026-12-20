# -*- coding: utf-8 -*-
"""POV #024 "oh no" meme edit.

Freeze the frame at 11.50 s (grape at the raccoon's lips, an instant before the bite), drop
Kreepa's "Oh No" bridge on the freeze, then let the video resume while the "oh no"s play over
the bite.

- freeze: 11.50 s -> 13.76 s (2.26 s = the first "oh no, oh no / oh no, no, no, no, no" stanza,
  audio 144.60 - 146.86 s of the track)
- the rest of the clip (11.50 -> 15.04) plays after the freeze: total 17.29 s
- birds bed (english_meadow @3300 s, -22 LUFS as in the approved master) ducks under the music
- music starts at 144.60 s on the track, faded out over the last 0.9 s
"""
import json
import os
import subprocess

SRC = r"E:\APEX\POV\Videos\pov_raccoon_grape_VERT.mp4"
OUT = r"E:\APEX\POV\Videos\pov_raccoon_grape_ohno_VERT.mp4"
MUSIC = r"E:\APEX\Tools\assets\music\kreepa_oh_no_bridge.mp3"
BED = r"E:\APEX\Tools\assets\english_meadow.mp3"
WORK = r"E:\APEX\POV\TestVideos\raccoon024-final\ohno"

FREEZE_T = 11.50
FREEZE_D = 2.26
MUSIC_START = 144.60
BED_OFFSET = 3300
TOTAL = 17.291667  # 276 + 54 + 85 frames @24fps
MUSIC_LEN = round(TOTAL - FREEZE_T, 3)   # 5.79
MUSIC_GAIN_DB = -2.0                      # raw bridge is -12.0 LUFS -> about -14
BED_LUFS = -22


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("FAILED: " + " ".join(cmd)[:300] + "\n" + r.stderr[-800:])
    return r


def main():
    os.makedirs(WORK, exist_ok=True)
    frame = os.path.join(WORK, "freeze_11.50.png")
    vmp4 = os.path.join(WORK, "v.mp4")
    wav = os.path.join(WORK, "a.wav")

    run(["ffmpeg", "-y", "-v", "error", "-ss", str(FREEZE_T), "-i", SRC,
         "-frames:v", "1", frame])

    # ---- video: 0-11.5 | freeze 2.26 s | 11.5-end
    fc = ("[0:v]trim=start=0:end=%s,setpts=PTS-STARTPTS,fps=24,format=yuv420p[v0];"
          "[1:v]scale=1080:1920,setsar=1,fps=24,format=yuv420p,trim=duration=%s[v1];"
          "[0:v]trim=start=%s,setpts=PTS-STARTPTS,fps=24,format=yuv420p[v2];"
          "[v0][v1][v2]concat=n=3:v=1:a=0[v]") % (FREEZE_T, FREEZE_D, FREEZE_T)
    run(["ffmpeg", "-y", "-v", "error", "-i", SRC, "-loop", "1", "-framerate", "24",
         "-t", str(FREEZE_D), "-i", frame, "-filter_complex", fc,
         "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-pix_fmt", "yuv420p", "-r", "24", vmp4])

    # ---- audio: birds bed (ducks under the music) + the oh-no bridge on the freeze
    dur = TOTAL
    fo = max(dur - 1.8, 0)
    fc2 = (
        "[1:a]aresample=44100,atrim=0:%s,asetpts=PTS-STARTPTS,"
        "afade=t=in:st=0:d=1.2,afade=t=out:st=%s:d=1.8,"
        "loudnorm=I=%s:TP=-1.5:LRA=11,"
        "volume='if(lt(t,%.2f),1,if(lt(t,%.2f),1-0.7*(t-%.2f)/0.4,0.3))':eval=frame[bed];"
        "[2:a]atrim=0:%s,asetpts=PTS-STARTPTS,aresample=44100,"
        "volume=%sdB,afade=t=in:st=0:d=0.05,afade=t=out:st=%.2f:d=0.9,"
        "adelay=%d|%d[mus];"
        "[bed][mus]amix=inputs=2:duration=first:normalize=0[a]"
    ) % (dur, fo, BED_LUFS, FREEZE_T, FREEZE_T + 0.4, FREEZE_T,
         MUSIC_LEN, MUSIC_GAIN_DB, MUSIC_LEN - 0.9,
         int(FREEZE_T * 1000), int(FREEZE_T * 1000))

    run(["ffmpeg", "-y", "-v", "error",
         "-i", SRC, "-ss", str(BED_OFFSET), "-t", str(dur + 0.5), "-i", BED,
         "-i", MUSIC,
         "-filter_complex", fc2, "-map", "[a]",
         "-c:a", "pcm_s16le", "-ar", "44100", wav])

    # ---- mux
    run(["ffmpeg", "-y", "-v", "error", "-i", vmp4, "-i", wav,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
         "-shortest", "-movflags", "+faststart", OUT])

    print(ffprobe(OUT))


def ffprobe(p):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,duration",
         "-show_entries", "format=duration,size", "-of", "json", p],
        capture_output=True, text=True).stdout
    return out


if __name__ == "__main__":
    main()
