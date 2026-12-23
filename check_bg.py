#!/usr/bin/env python3
import json, subprocess, sys
try:
    raw = subprocess.check_output(["hyprctl", "monitors", "-j"], text=True, stderr=subprocess.DEVNULL)
    m = json.loads(raw)[0]
    scale = float(m.get("scale", 1.0) or 1.0)
    w, h = int(m["width"] / scale), int(m["height"] / scale)
    x = max(0, w // 2 - 40)
    y = max(0, h - 120)
    out = subprocess.check_output(
        ["sh", "-c", f"grim -g {x},{y}\\ 80x80 - | magick - -colorspace Gray -format \"%[fx:mean]\" info:"],
        text=True, stderr=subprocess.DEVNULL, timeout=3
    ).strip()
    print("light" if float(out) > 0.55 else "dark")
except Exception:
    print("dark")
