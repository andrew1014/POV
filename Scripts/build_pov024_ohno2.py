# -*- coding: utf-8 -*-
"""POV #024 "Oh No" meme edit v2 - the song from the beginning, one beat per "oh no".

The Kreepa track runs from 0:00 at the top of the video. Its first "oh no" is at 22.90 s, so the
song is cut to it at the 11.50 s video freeze (song 22.9 lands on video 11.5 -> offset 11.40 s).
From there every "oh no" hit in the song gets one shot:

    oh no  22.90 -> video 11.50   freeze frame (about to bite)
    oh no  24.60 -> video 13.20   zoom on the mouth / grape
    oh no  27.33 -> video 15.93   cut to the other raccoon's face
    oh no  28.35 -> video 16.95   the viewer's own empty paws
    (end)  30.05 -> video 18.65

Shots B/C/D are 9:16 crops of the raw 1920x1072 frame at 11.5 s, upscaled to 1080x1920.
Shot B gets a slow push-in (zoompan).
"""
import os
import subprocess

RAW = r"E:\APEX\POV\TestVideos\raccoon024-final\render.mp4"      # 1920x1072 pixverse render
VERT = r"E:\APEX\POV\Videos\pov_raccoon_grape_VERT.mp4"          # 1080x1920 clean master
SONG = r"E:\APEX\Tools\assets\music\kreepa_oh_no.mp3"
WORK = r"E:\APEX\POV\TestVideos\raccoon024-final\ohno2"
OUT = r"E:\APEX\POV\Videos\pov_raccoon_grape_ohno2_VERT.mp4"

FREEZE_T = 11.50
SONG_OFFSET = 22.90 - FREEZE_T          # 11.40
CUT_A = 22.90
CUT_B = 24.60
CUT_C = 27.33
CUT_D = 28.35
CUT_END = 30.05

# 9:16 crops from the 1920x1072 raw frame at 11.5 s: (x, y, w, h)
CROPS = {
    "b": (920, 0, 603, 1072),   # big raccoon mouth / grape
    "c": (200, 0, 603, 1072),   # the other raccoon's face
    "d": (650, 0, 603, 1072),   # the viewer's empty paws
}

GAIN_DB = -2.0


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise SystemExit("FAILED: " + " ".join(cmd)[:300] + "\n" + r.stderr[-800:])
    return r


def probe(p):
    return subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,duration",
         "-show_entries", "format=duration,size", "-of", "json", p],
        capture_output=True, text=True).stdout


def main():
    os.makedirs(WORK, exist_ok=True)
    raw_frame = os.path.join(WORK, "raw_11.5.png")
    freezef = os.path.join(WORK, "freeze_11.5.png")

    run(["ffmpeg", "-y", "-v", "error", "-ss", str(FREEZE_T), "-i", RAW,
         "-frames:v", "1", raw_frame])
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(FREEZE_T), "-i", VERT,
         "-frames:v", "1", freezef])

    paths = {}
    for k, (x, y, w, h) in CROPS.items():
        p = os.path.join(WORK, f"crop_{k}.png")
        run(["ffmpeg", "-y", "-v", "error", "-i", raw_frame,
             "-vf", f"crop={w}:{h}:{x}:{y}", p])
        paths[k] = p

    dA = CUT_B - CUT_A           # 1.70
    dB = CUT_C - CUT_B           # 2.73
    dC = CUT_D - CUT_C           # 1.02
    dD = CUT_END - CUT_D         # 1.70

    fc = (
        # original video up to the freeze
        "[0:v]trim=start=0:end=%.2f,setpts=PTS-STARTPTS,fps=24,format=yuv420p[v0];"
        # A - freeze frame
        "[1:v]fps=24,setsar=1,format=yuv420p,trim=duration=%.2f[v1];"
        # B - zoom on the mouth (slow push-in 1.00 -> 1.12 over the shot)
        "[2:v]fps=24,scale=1080:1920:flags=lanczos,"
        "zoompan=z='1+0.12*on/%.0f':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        "d=%.0f:s=1080x1920:fps=24,setsar=1,format=yuv420p[v2];"
        # C - other raccoon
        "[3:v]fps=24,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p,trim=duration=%.2f[v3];"
        # D - empty paws
        "[4:v]fps=24,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p,trim=duration=%.2f[v4];"
        "[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[v]"
    ) % (FREEZE_T, dA, dB * 24, dB * 24, dC, dD)

    vmp4 = os.path.join(WORK, "v.mp4")
    run(["ffmpeg", "-y", "-v", "error",
         "-i", VERT, "-loop", "1", "-t", str(dA), "-i", freezef,
         "-i", paths["b"],
         "-loop", "1", "-framerate", "24", "-t", str(dC + 0.5), "-i", paths["c"],
         "-loop", "1", "-framerate", "24", "-t", str(dD + 0.5), "-i", paths["d"],
         "-filter_complex", fc, "-map", "[v]", "-an",
         "-c:v", "libx264", "-crf", "18", "-preset", "medium",
         "-pix_fmt", "yuv420p", "-r", "24", vmp4])

    # ---- audio: song 0 -> 11.5, cut to 22.9 -> 30.05 (offset 11.40), -2 dB, fade tail
    total = CUT_END - SONG_OFFSET
    tail = total - 0.45
    wav = os.path.join(WORK, "a.wav")
    fc2 = (
        "[1:a]atrim=start=0:end=%.2f,asetpts=PTS-STARTPTS,aresample=44100,"
        "afade=t=in:st=0:d=0.02,afade=t=out:st=%.2f:d=0.06[a0];"
        "[1:a]atrim=start=%.2f:end=%.2f,asetpts=PTS-STARTPTS,aresample=44100,"
        "afade=t=in:st=0:d=0.06[a1];"
        "[a0][a1]concat=n=2:v=0:a=1,afade=t=out:st=%.2f:d=0.45,volume=%sdB[a]"
    ) % (FREEZE_T, FREEZE_T - 0.06, CUT_A, CUT_END, tail, GAIN_DB)

    run(["ffmpeg", "-y", "-v", "error", "-i", vmp4, "-i", SONG,
         "-filter_complex", fc2, "-map", "[a]", "-c:a", "pcm_s16le", "-ar", "44100", wav])

    run(["ffmpeg", "-y", "-v", "error", "-i", vmp4, "-i", wav,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", OUT])

    print(probe(OUT))


if __name__ == "__main__":
    main()
