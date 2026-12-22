#!/usr/bin/env python3
"""Minimal zero-dependency RMS silence detector for hands-free Omarchy Glide."""
import array, math, subprocess, sys, time

RATE = 16000
CHUNK_BYTES = int(RATE * 0.1) * 2  # 100ms of s16le mono
SPEECH_THRESH = 550.0
SILENCE_THRESH = 380.0
SILENCE_CHUNKS = 12  # 1.2s of silence after speech

proc = subprocess.Popen(
    ["parec", "--rate=16000", "--channels=1", "--format=s16le"],
    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
)
spoke = False
quiet = 0
try:
    while True:
        buf = proc.stdout.read(CHUNK_BYTES)
        if not buf or len(buf) < CHUNK_BYTES:
            break
        samples = array.array("h")
        samples.frombytes(buf)
        rms = math.sqrt(sum(s * s for s in samples) / len(samples))
        if not spoke:
            if rms > SPEECH_THRESH:
                spoke = True
                quiet = 0
        else:
            if rms < SILENCE_THRESH:
                quiet += 1
                if quiet >= SILENCE_CHUNKS:
                    print("STOP", flush=True)
                    break
            else:
                quiet = 0
finally:
    proc.terminate()
