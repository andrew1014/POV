#!/usr/bin/env python3
"""Rebuild the POV #021 audio so each foley hit lands at a known level.

There is no monitor here, so placement is done by measurement instead of by ear:
decode each slice, measure its RMS, compute the gain needed to hit a target RMS
inside the finished mix, then build one ffmpeg pass with those exact gains.

Targets (RMS of the slice as it sits in the mix):
  claw scratches  -20 dB   (the point of the sound design - must sit above the bed)
  bark rub        -28 dB   (texture under the landing)
  squirrel chirps -30 dB   (distant, another tree)
  birdsong bed    -26 dB   (present, not dominant)
"""
import json
import subprocess

SR = 16000
SRC = "E:/APEX/POV/TestVideos/pov021b-squirrel-canopy-leap/final15/render.mp4"
OUT = "E:/APEX/POV/Videos/pov_squirrel_canopy_VERT.mp4"
BED = "E:/APEX/Tools/assets/english_meadow.mp3"
SCR = "E:/APEX/Tools/assets/foley/811809_13183432.mp3"
CHI = "E:/APEX/Tools/assets/foley/494745_6908415.mp3"
RUB = "E:/APEX/Tools/assets/foley/846406_1856262.mp3"
CUT = 10.87
BED_OFFSET = 1200

# (file, start, length, delay_ms, target_rms_db, fade_in, fade_out)
HITS = [
    (SCR, 29.0, 0.70, 300,  -20.0, 0.05, 0.25),
    (SCR, 30.2, 0.70, 6350, -20.0, 0.05, 0.25),
    (SCR, 36.6, 0.70, 9350, -20.0, 0.05, 0.25),
    (RUB, 0.0,  1.30, 4150, -28.0, 0.08, 0.40),
    (CHI, 23.0, 0.90, 1600, -30.0, 0.10, 0.30),
    (CHI, 32.0, 0.90, 8200, -30.0, 0.10, 0.30),
]


def rms_db(path, start, length):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", path,
         "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
        capture_output=True, check=True).stdout
    import numpy as np
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if x.size == 0:
        return -99.0
    return 20 * float(np.log10((x ** 2).mean() ** 0.5 + 1e-9))


def gain(target, measured):
    return round(target - measured, 2)


cmd = ["ffmpeg", "-y", "-v", "error", "-i", SRC]
cmd += ["-ss", str(BED_OFFSET), "-t", str(CUT), "-i", BED]
for f, s, ln, *_ in HITS:
    cmd += ["-ss", str(s), "-t", str(ln), "-i", f]

graph = ["[0:v]trim=0:%s,setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos[v]" % CUT]
bed_rms = rms_db(BED, BED_OFFSET, CUT)
graph.append(f"[1:a]volume={gain(-26.0, bed_rms)}dB,afade=t=in:st=0:d=0.8,"
             f"afade=t=out:st={CUT-1.2:.2f}:d=1.2[a1]")

labels = ["[a1]"]
report = []
for i, (f, s, ln, delay, target, fi, fo) in enumerate(HITS, start=2):
    measured = rms_db(f, s, ln)
    g = gain(target, measured)
    out_end = ln
    graph.append(
        f"[{i}:a]volume={g}dB,afade=t=in:st=0:d={fi},"
        f"afade=t=out:st={max(0.0, out_end - fo):.2f}:d={fo},adelay={delay}[a{i}]")
    labels.append(f"[a{i}]")
    report.append((f.split('/')[-1], s, ln, delay, round(measured, 1), g, target))

graph.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:dropout_transition=0[mix]")
graph.append("[mix]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100[a]")

cmd += ["-filter_complex", ";".join(graph), "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "24",
        "-c:a", "aac", "-b:a", "160k", "-shortest", OUT]

print("slice                                   start  len   delay   measured   gain   target")
for r in report:
    print(f"{r[0]:<38} {r[1]:>5} {r[2]:>4}  {r[3]:>5}  {r[4]:>7}dB {r[5]:>+6}dB {r[6]:>6}dB")

subprocess.run(cmd, check=True)
print("\nwrote", OUT)
