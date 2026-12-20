# -*- coding: utf-8 -*-
"""POV #024 (raccoon, pixverse 1080p landscape) -> 1080x1920 blur-pad + river/birds bed.

Same construction as POV #002 (the otter): pixverse returned 1920x1072 landscape, so the
vertical is made by the channel's blur-pad route (sharp 1080x1080 band, blurred fill).
Bed: english_meadow.mp3 @3300 s (birds only - no water), loudnorm to -22 LUFS (~ -21.3 measured).
"""
import json
import os
import subprocess

SRC = r"E:\APEX\POV\TestVideos\raccoon024-final\render.mp4"
DST = r"E:\APEX\POV\Videos\pov_raccoon_grape_VERT.mp4"
BED = r"E:\APEX\Tools\assets\english_meadow.mp3"
BED_OFFSET = 3300  # bird-only bed, fresh window (spent: 60..2700)
LUFS = "-22"  # Andrew 2026-12-20: previous mix was too loud; river removed entirely

BLURPAD = ("[0:v]split[bg][fg];[bg]scale=1080:1920,boxblur=18:2[b];"
           "[fg]scale=-1:1080[f];[b][f]overlay=(W-w)/2:(H-h)/2[v]")


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
         "-show_entries", "format=duration", "-of", "json", path],
        capture_output=True, text=True, timeout=60).stdout
    d = json.loads(out)
    w = h = 0
    has_audio = False
    for s in d["streams"]:
        if s["codec_type"] == "video":
            w, h = s["width"], s["height"]
        if s["codec_type"] == "audio":
            has_audio = True
    return w, h, float(d["format"]["duration"]), has_audio


def main():
    w, h, dur, has_a = probe(SRC)
    print(f"source: {w}x{h} {dur:.2f}s audio={'YES' if has_a else 'NO'}")
    if h > w:
        raise SystemExit("source is already vertical - use finish_vertical.py")

    tmp = r"E:\APEX\POV\TestVideos\raccoon024-final\_amb_tmp.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(BED_OFFSET), "-t", f"{dur + 0.3:.2f}",
                    "-i", BED, "-ac", "1", "-ar", "44100", tmp], check=True)

    chain = (BLURPAD + ";"
             f"[1:a]afade=t=in:st=0:d=1.4,afade=t=out:st={max(dur - 1.8, 0):.2f}:d=1.8,"
             f"loudnorm=I={LUFS}:TP=-1.5:LRA=11,aresample=44100[a]")
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    if os.path.exists(DST):
        os.remove(DST)

    cmd = ["ffmpeg", "-y", "-v", "error", "-i", SRC, "-i", tmp,
           "-filter_complex", chain, "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", DST]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("ffmpeg failed: " + r.stderr.strip()[:500])
    os.remove(tmp)

    w2, h2, dur2, a2 = probe(DST)
    print(f"final:  {w2}x{h2} {dur2:.2f}s audio={'YES' if a2 else 'NO'}")
    vol = subprocess.run(["ffmpeg", "-v", "info", "-i", DST, "-vn", "-af", "volumedetect",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    for line in vol.splitlines():
        if "mean_volume" in line or "max_volume" in line:
            print("  " + line.split("] ")[-1])
    ok = (h2 > w2) and a2
    print("UPLOAD-READY" if ok else "NOT READY")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()