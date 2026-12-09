#!/usr/bin/env python3
"""Find usable windows inside the downloaded CC0 foley files.

There is no way to hear these, so the job is to map the amplitude envelope and
report where events actually are: loud bursts vs quiet stretches. Then the human
pick is a judgement call made on numbers + the source description.

Usage: python3 inspect_foley.py <file> [<file> ...]
"""
import subprocess
import sys

import numpy as np

SR = 8000


def decode(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def envelope(x, win=0.1):
    n = int(SR * win)
    if len(x) < n:
        return np.array([])
    trimmed = x[: len(x) - len(x) % n]
    frames = trimmed.reshape(-1, n)
    return 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)) + 1e-9)


def main():
    for path in sys.argv[1:]:
        x = decode(path)
        env = envelope(x)
        dur = len(x) / SR
        print(f"\n{path}")
        print(f"  duration {dur:.2f}s   rms {20*np.log10(np.sqrt((x**2).mean())+1e-9):.1f} dB   "
              f"peak {20*np.log10(np.abs(x).max()+1e-9):.1f} dB")
        if env.size == 0:
            continue
        # per-second summary
        per_s = [env[i:i + 10].max() for i in range(0, env.size, 10)]
        loud = int(np.percentile(env, 90))
        print(f"  per-second peak dB: " + " ".join(f"{v:.0f}" for v in per_s[:40]))
        # contiguous loud stretches (candidate events), 0.2s+ above the 75th percentile
        thresh = np.percentile(env, 75)
        mask = env > thresh
        runs, start = [], None
        for i, m in enumerate(mask):
            if m and start is None:
                start = i
            elif not m and start is not None:
                runs.append((start / 10, i / 10))
                start = None
        if start is not None:
            runs.append((start / 10, mask.size / 10))
        runs = [r for r in runs if r[1] - r[0] >= 0.2]
        runs.sort(key=lambda r: r[1] - r[0], reverse=True)
        print(f"  loudest stretches (start-end s): " +
              ", ".join(f"{a:.1f}-{b:.1f}" for a, b in runs[:8]))


if __name__ == "__main__":
    main()
