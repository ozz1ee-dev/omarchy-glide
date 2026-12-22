#!/usr/bin/env python3
import json, os, shutil, subprocess

def get_opencode():
    try:
        out = subprocess.check_output(["opencode", "models"], text=True, stderr=subprocess.DEVNULL, timeout=8)
        return [l.strip() for l in out.splitlines() if "/" in l.strip()]
    except Exception:
        return []

def get_codex():
    cache = os.path.expanduser("~/.codex/models_cache.json")
    if os.path.exists(cache):
        try:
            d = json.load(open(cache))
            items = d.get("models", d if isinstance(d, list) else [])
            slugs = [m.get("slug") or m.get("id") for m in items if isinstance(m, dict)]
            slugs = [s for s in slugs if s]
            if slugs:
                return ["default"] + slugs
        except Exception:
            pass
    oc = [m.split("/", 1)[1] for m in get_opencode() if m.startswith("openai/")]
    return ["default"] + oc

def get_agy():
    try:
        out = subprocess.check_output(["agy", "models"], text=True, stderr=subprocess.STDOUT, timeout=8)
        lines = [l.strip().split()[0] for l in out.splitlines() if l.strip() and "error" not in l.lower() and "fetch" not in l.lower()]
        return ["default"] + lines if lines else ["default"]
    except Exception:
        return ["default"]

def get_claude():
    return ["default", "sonnet", "opus", "haiku"]

result = {}
if shutil.which("claude"):
    result["claude"] = get_claude()
if shutil.which("codex"):
    result["codex"] = get_codex()
if shutil.which("opencode"):
    result["opencode"] = get_opencode()
if shutil.which("agy"):
    result["agy"] = get_agy()

print(json.dumps(result, ensure_ascii=False))
