#!/usr/bin/env python3
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request

HOME = os.path.expanduser("~")
OVERLAY_FILE = "/tmp/omarchy-glide-overlay.json"
HISTORY_FILE = "/tmp/omarchy-glide-history.json"
ELEMENTS = []
CONFIG_FILE = os.path.join(HOME, ".config/omarchy-glide/config.json")

DEFAULT_CONFIG = {
    "backend": "codex",
    "codex_model": "default",
    "opencode_model": "opencode-go/deepseek-v4.1-flash",
    "base_url": "https://openrouter.ai/api/v1",
    "api_key": "",
    "model": "google/gemini-2.5-flash",
    "overlay_ttl_seconds": 8
}

VISUAL_HINTS = ("pokaż", "pokaz", "zaznacz", "wskaż", "wskaz", "gdzie", "ekran", "przycisk", "narysuj", "ramk", "strzał", "strzal", "ikon")

def load_config():
    if not os.path.exists(CONFIG_FILE):
        os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return dict(DEFAULT_CONFIG)
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        d = dict(DEFAULT_CONFIG)
        d.update(json.load(f))
        return d

def set_overlay(items, ttl_s=8):
    payload = {
        "items": items,
        "expiresAt": int((time.time() + ttl_s) * 1000) if items else 0
    }
    tmp = OVERLAY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    os.replace(tmp, OVERLAY_FILE)


def screen_size():
    try:
        raw = subprocess.check_output(["hyprctl", "monitors", "-j"], text=True, stderr=subprocess.DEVNULL)
        m = json.loads(raw)[0]
        scale = float(m.get("scale", 1.0) or 1.0)
        return int(m["width"] / scale), int(m["height"] / scale)
    except Exception:
        return 1728, 1117

def hypr_windows():
    try:
        raw = subprocess.check_output(["hyprctl", "clients", "-j"], text=True, stderr=subprocess.DEVNULL)
        data = json.loads(raw)
        return [{"class": c.get("class"), "title": c.get("title"), "at": c.get("at"), "size": c.get("size"), "ws": c.get("workspace", {}).get("name")} for c in data]
    except Exception:
        return []


def installed_apps():
    apps = []
    seen = set()
    for base in (os.path.expanduser("~/.local/share/applications"), "/usr/share/applications"):
        if not os.path.isdir(base):
            continue
        for fn in sorted(os.listdir(base)):
            if not fn.endswith(".desktop"):
                continue
            name = exe = ""
            hidden = False
            try:
                with open(os.path.join(base, fn), "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("[") and line != "[Desktop Entry]":
                            break
                        if line.startswith("Name=") and not name:
                            name = line[5:].strip()
                        elif line.startswith("Exec=") and not exe:
                            exe = line[5:].strip().replace("%U", "").replace("%u", "").replace("%F", "").replace("%f", "").strip()
                        elif line in ("NoDisplay=true", "Hidden=true"):
                            hidden = True
            except Exception:
                continue
            if name and exe and not hidden and name.lower() not in seen:
                seen.add(name.lower())
                apps.append({"name": name, "exec": exe})
    return apps

def needs_screenshot(prompt):
    p = prompt.lower()
    return any(w in p for w in VISUAL_HINTS)


def load_history():
    try:
        if os.path.exists(HISTORY_FILE):
            return json.load(open(HISTORY_FILE, "r", encoding="utf-8"))[-6:]
    except Exception:
        pass
    return []

def append_history(user_prompt, action_line):
    try:
        h = load_history()
        if h and h[-1].get("prompt") == user_prompt:
            h[-1].setdefault("actions", []).append(action_line)
            h[-1]["actions"] = h[-1]["actions"][-8:]
        else:
            h.append({"prompt": user_prompt, "actions": [action_line]})
            h = h[-6:]
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(h, f, ensure_ascii=False)
    except Exception:
        pass

def load_elements():
    global ELEMENTS
    try:
        raw = subprocess.check_output(["python3", os.path.expanduser("~/Projects/omarchy-glide/elements.py")], text=True, stderr=subprocess.DEVNULL, timeout=3)
        ELEMENTS = json.loads(raw)
    except Exception:
        ELEMENTS = []
    return ELEMENTS

def browser_focused():
    try:
        out = subprocess.check_output(["hyprctl", "activewindow", "-j"], stderr=subprocess.DEVNULL, text=True, timeout=0.6)
        cls = (json.loads(out).get("class") or "").lower()
        return any(b in cls for b in ("chrome", "chromium", "brave", "vivaldi"))
    except Exception:
        return False

def cdp_alive():
    try:
        with urllib.request.urlopen("http://127.0.0.1:9222/json/version", timeout=0.4) as r:
            return r.status == 200
    except Exception:
        return False

def _seed_cdp_profile(profile):
    src = os.path.expanduser("~/.config/google-chrome")
    src_def = os.path.join(src, "Default")
    dst_def = os.path.join(profile, "Default")
    if os.path.exists(dst_def) or not os.path.isdir(src_def):
        return
    import shutil
    ignore = shutil.ignore_patterns(
        "Cache", "Code Cache", "GPUCache", "GrShaderCache", "ShaderCache",
        "Service Worker", "Singleton*", "Crashpad", "BrowserMetrics*", "LOCK",
    )
    os.makedirs(profile, exist_ok=True)
    local_state = os.path.join(src, "Local State")
    if os.path.isfile(local_state):
        shutil.copy2(local_state, os.path.join(profile, "Local State"))
    shutil.copytree(src_def, dst_def, ignore=ignore, symlinks=True, ignore_dangling_symlinks=True)

def cdp_chrome_cmd(url=None):
    profile = os.path.expanduser("~/.config/omarchy-glide-chrome")
    _seed_cdp_profile(profile)
    os.makedirs(profile, exist_ok=True)
    cmd = [
        "setsid", "-f", "google-chrome-stable",
        "--remote-debugging-port=9222",
        f"--user-data-dir={profile}",
        "--password-store=gnome-libsecret",
        "--force-renderer-accessibility",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    if url:
        cmd.append(url)
    return cmd

def get_cdp_elements():
    if not browser_focused():
        return ""
    try:
        out = subprocess.check_output(
            ["python3", os.path.expanduser("~/Projects/omarchy-glide/cdp.py"), "list"],
            stderr=subprocess.DEVNULL, text=True, timeout=2.5,
        ).strip()
        items = json.loads(out) if out else []
        dbg(f"CDP: {len(items)} elements")
        if not items:
            return ""
        lines = [f"#{it['id']} <{it['tag']}> {it['text']!r} ({it['x']},{it['y']})" for it in items[:40]]
        url = subprocess.check_output(
            ["python3", os.path.expanduser("~/Projects/omarchy-glide/cdp.py"), "url"],
            stderr=subprocess.DEVNULL, text=True, timeout=1.5,
        ).strip()
        tabs_txt = ""
        try:
            tout = subprocess.check_output(
                ["python3", os.path.expanduser("~/Projects/omarchy-glide/cdp.py"), "tabs"],
                stderr=subprocess.DEVNULL, text=True, timeout=1.5,
            ).strip()
            tlist = json.loads(tout) if tout else []
            if tlist:
                tabs_txt = "\nOPEN BROWSER TABS:\n" + "\n".join(f"- {tb['title']} ({tb['url']})" for tb in tlist[:12])
        except Exception:
            pass
        return f"\nACTIVE BROWSER TAB: {url}{tabs_txt}\n(If ACTIVE BROWSER TAB already matches the requested site, do NOT press ctrl+Tab — act directly.)\nBROWSER DOM ELEMENTS (prefer click #id and type <text>):\n" + "\n".join(lines) + "\n"
    except Exception:
        return ""

def build_prompt(prompt, has_shot):
    wins = hypr_windows()
    apps = installed_apps()
    elems = load_elements()
    return (
        get_cdp_elements()
        +         "You are Omarchy Glide, a fast Hyprland desktop assistant (like Hyperglide). "
        "Output ONLY plain action lines (no markdown, no explanations, no JSON). "
        "Each line executes immediately:\n"
        "workspace <number>\n"
        "wait <ms> (keep short, e.g. 100-200ms)\n"
        "focus <window-class>\n"
        "open <https://url>\n"
        "launch <command>\n"
        "key <Return|Tab|Escape|...>\n"
        "type <text>\n"
        "box <x> <y> <w> <h> <badge_num> <label>\n"
        "point <x> <y> <label>\n"
        "arrow <x1> <y1> <x2> <y2>\n"
        "clear\n"
        "click <#id or x y>\n"
        "scroll <up|down> <steps>\n"
        "look (take a fresh screenshot and continue next step)\n"
        "say <short status in Polish or English only; if speech recognition looks garbled or in another language, politely ask in Polish to repeat>\n"
        "Rules: if cookie/consent banners are visible, accept/dismiss them with click <#id or x y>. To launch an app, ONLY use an exact exec from Installed apps. If the requested app is NOT in Installed apps and NOT in Windows, do NOT switch workspaces or guess commands — reply only with: say Nie znalazłem tej aplikacji w systemie. When clicking and typing, rely on the live click ripple (and an optional flowing arrow between steps) instead of drawing big static boxes over the window. Only use box/point when the user explicitly asks to point out or highlight something. If the user's request has multiple steps (e.g. open a page AND then click/read/type/draft something on it), emit `look` at the end of your step so you automatically continue with a fresh screenshot without waiting for the user! Once you have already answered the user with `say`, do NOT emit `look`. Never guess or click a specific provider, account, option, or destructive action the user did not explicitly name; if a choice is ambiguous, stop and ask the user with `say`. For opening app Settings in desktop/Electron apps, prefer `key ctrl+comma` when applicable, or click the exact icon center and verify with `look`. After completing a request, always give a short voice confirmation with `say` (3-8 words, e.g. Opening Chrome. / Otwieram ustawienia. / Gotowe.), never long paragraphs.\n\n"
        f"Screen size: {screen_size()[0]}x{screen_size()[1]}\n"
        f"Windows: {json.dumps(wins, ensure_ascii=False)}\n"
        f"Installed apps: {json.dumps(apps, ensure_ascii=False)}\n"
        f"Elements (prefer click #id over raw pixels!): {json.dumps([{k: e[k] for k in ('id', 'role', 'name')} for e in elems], ensure_ascii=False)}\n"
        f"Screenshot attached: {has_shot}\n"
        f"Recent session history: {json.dumps(load_history(), ensure_ascii=False)}\nUser instruction: {prompt}"
    )

def exec_line(line, draws, ttl_s):
    line = line.strip()
    if not line or line.startswith("```") or line.startswith("#"):
        return None
    parts = line.split(" ", 1)
    cmd = parts[0].lower()
    rest = parts[1].strip() if len(parts) > 1 else ""

    if cmd == "workspace" and rest:
        with open("/tmp/omarchy-glide-ws", "w") as wf: wf.write(rest.strip())
        subprocess.run(["hyprctl", "dispatch", f"hl.dsp.focus({{ workspace = {rest} }})"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif cmd == "wait" and rest:
        time.sleep(min(3.0, int(rest) / 1000.0))
    elif cmd == "focus" and rest:
        subprocess.run(["hyprctl", "dispatch", f"hl.dsp.focus({{ window = \"class:{rest}\" }})"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif cmd == "open" and rest:
        url = rest.strip('"').strip("'")
        if cdp_alive():
            subprocess.run(["python3", os.path.expanduser("~/Projects/omarchy-glide/cdp.py"), "open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        else:
            subprocess.Popen(cdp_chrome_cmd(url), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(25):
                if cdp_alive(): break
                time.sleep(0.15)
    elif cmd == "launch" and rest:
        before = len(hypr_windows())
        env = dict(os.environ)
        env["PATH"] = os.path.expanduser("~/.local/bin") + ":" + env.get("PATH", "")
        if any(b in rest for b in ("omarchy-launch-browser", "google-chrome", "chromium", "brave")) and not cdp_alive():
            subprocess.Popen(cdp_chrome_cmd(), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            cmd_str = rest
            subprocess.Popen(["setsid", "-f", "sh", "-c", cmd_str], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(48):
            time.sleep(0.25)
            if len(hypr_windows()) > before:
                break
    elif cmd == "key" and rest:
        parts_k = [x.strip().lower() for x in rest.split("+") if x.strip()]
        if len(parts_k) == 1:
            subprocess.run(["wtype", "-k", rest], check=False)
        else:
            mods, key = parts_k[:-1], parts_k[-1]
            args = []
            for m in mods: args += ["-M", m]
            args += ["-k", key]
            for m in reversed(mods): args += ["-m", m]
            subprocess.run(["wtype"] + args, check=False)
    elif cmd == "type" and rest:
        if browser_focused() and cdp_alive():
            out = subprocess.check_output(
                ["python3", os.path.expanduser("~/Projects/omarchy-glide/cdp.py"), "type", rest],
                stderr=subprocess.DEVNULL, text=True, timeout=2.5,
            ).strip()
            dbg(f"TYPE_DOM -> {out}")
            if out == "OK":
                return None
        subprocess.run(["wtype", rest], check=False)
    elif cmd == "click":
        toks = rest.split()
        cx = cy = None
        if toks and toks[0].startswith("#"):
            try:
                out = subprocess.check_output(
                    ["python3", os.path.expanduser("~/Projects/omarchy-glide/cdp.py"), "click", toks[0]],
                    stderr=subprocess.DEVNULL, text=True, timeout=2.5,
                ).strip()
                dbg(f"CLICK_DOM {toks[0]} -> {out}")
                if out == "OK":
                    return None
            except Exception:
                pass
            try:
                eid = int(toks[0][1:])
                match = next((e for e in ELEMENTS if e["id"] == eid), None)
                if match:
                    cx, cy = int(match["x"]), int(match["y"])
            except Exception:
                pass
        elif len(toks) >= 2:
            sw, sh = screen_size()
            cx = max(0, min(sw - 1, int(toks[0])))
            cy = max(0, min(sh - 1, int(toks[1])))
        if cx is not None and cy is not None:
            subprocess.run(["hyprctl", "dispatch", f"hl.dsp.cursor.move({{x={cx},y={cy}}})"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            draws.clear()
            set_overlay([], 0)
            time.sleep(0.06)
            yenv = dict(os.environ)
            yenv["YDOTOOL_SOCKET"] = f"/run/user/{os.getuid()}/.ydotool_socket"
            r1 = subprocess.run(["ydotool", "click", "0x40"], env=yenv, capture_output=True, text=True)
            time.sleep(0.06)
            r2 = subprocess.run(["ydotool", "click", "0x80"], env=yenv, capture_output=True, text=True)
            dbg(f"CLICK ({cx},{cy}) down={r1.returncode}:{r1.stderr.strip()} up={r2.returncode}:{r2.stderr.strip()}")
            draws.append({"type": "ripple", "x": int(toks[0]), "y": int(toks[1]), "born": int(time.time() * 1000)})
            set_overlay(draws, ttl_s)
    elif cmd == "scroll":
        toks = rest.split()
        direction = toks[0].lower() if toks else "down"
        steps = min(20, int(toks[1])) if len(toks) >= 2 else 5
        key = "Page_Down" if direction == "down" else "Page_Up"
        for _ in range(steps):
            subprocess.run(["wtype", "-k", "Down" if direction == "down" else "Up"], check=False)
            time.sleep(0.08)
    elif cmd == "clear":
        draws.clear()
        set_overlay([], 0)
    elif cmd == "box":
        toks = rest.split(" ", 5)
        if len(toks) >= 4:
            item = {"type": "box", "x": int(toks[0]), "y": int(toks[1]), "w": int(toks[2]), "h": int(toks[3])}
            if len(toks) >= 5: item["badge"] = toks[4]
            if len(toks) >= 6: item["label"] = toks[5]
            draws.append(item)
            set_overlay(draws, ttl_s)
    elif cmd == "point":
        toks = rest.split(" ", 2)
        if len(toks) >= 2:
            item = {"type": "point", "x": int(toks[0]), "y": int(toks[1])}
            if len(toks) >= 3: item["label"] = toks[2]
            draws.append(item)
            set_overlay(draws, ttl_s)
    elif cmd == "arrow":
        toks = rest.split(" ", 3)
        if len(toks) >= 4:
            draws.append({"type": "arrow", "x1": int(toks[0]), "y1": int(toks[1]), "x2": int(toks[2]), "y2": int(toks[3])})
            set_overlay(draws, ttl_s)
    elif cmd == "look":
        return "__LOOK__"
    elif cmd == "say" and rest:
        print(rest, flush=True)
        subprocess.run(["python3", os.path.expanduser("~/Projects/omarchy-glide/speak.py"), rest], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        return rest
    return None

def dbg(msg):
    with open("/tmp/omarchy-glide-debug.log", "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def run_streaming_cli(cmd, ttl_s):
    draws = []
    said = None
    wants_look = False
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
    deadline = time.time() + 35
    try:
        for line in proc.stdout:
            if time.time() > deadline:
                proc.kill()
                print("Timeout (35s): agent nie odpowiedział", flush=True)
                return
            dbg("LINE: " + line.rstrip())
            if line.strip(): append_history(CURRENT_PROMPT, line.strip())
            msg = exec_line(line, draws, ttl_s)
            if msg == "__LOOK__" and not said:
                wants_look = True
            elif msg:
                said = msg
        proc.wait(timeout=max(1, int(deadline - time.time())))
    except subprocess.TimeoutExpired:
        proc.kill()
        print("Timeout (35s): agent nie odpowiedział", flush=True)
        return
    if proc.returncode != 0 and not said:
        err = (proc.stderr.read() or "").strip().splitlines()
        print(f"Błąd CLI: {err[-1][:120]}" if err else f"Błąd CLI (exit {proc.returncode})", flush=True)
    elif not said and not wants_look:
        print("Gotowe", flush=True)
    return wants_look

CURRENT_PROMPT = ""

def take_shot(shot):
    subprocess.run(["grim", "-s", "1", shot], check=True)
    if browser_focused():
        return
    try:
        wh = subprocess.check_output(["magick", "identify", "-format", "%w %h", shot], text=True, timeout=1.5).strip().split()
        w, h = int(wh[0]), int(wh[1])
        draws = []
        for x in range(100, w, 100):
            draws.append(f"line {x},0 {x},{h}")
            draws.append(f"text {x+3},14 '{x}'")
        for y in range(100, h, 100):
            draws.append(f"line 0,{y} {w},{y}")
            draws.append(f"text 4,{y-4} '{y}'")
        subprocess.run(
            ["magick", shot, "-stroke", "rgba(255,80,80,0.28)", "-strokewidth", "1",
             "-fill", "rgba(255,255,255,0.85)", "-pointsize", "12",
             "-draw", " ".join(draws), shot],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2.5, check=False,
        )
    except Exception:
        pass

def run_task(prompt):
    global CURRENT_PROMPT
    CURRENT_PROMPT = prompt
    dbg(f"=== ASK: {prompt} ===")
    cfg = load_config()
    ttl_s = cfg.get("overlay_ttl_seconds", 8)
    has_shot = True
    shot = "/tmp/omarchy-glide-shot.png"
    if has_shot:
        take_shot(shot)
    full_prompt = build_prompt(prompt, has_shot)
    b = cfg.get("backend", "codex")

    if b in ("codex", "opencode", "claude", "agy"):
        for step in range(12):
            if step > 0:
                time.sleep(0.6)
                take_shot(shot)
                full_prompt = build_prompt(f"{prompt} (Step {step+1}/12 — continue from the fresh screenshot.)", True)
            if b == "codex":
                cmd = ["codex", "exec", "--skip-git-repo-check", "-c", "model_reasoning_effort=low"]
                cm = cfg.get("codex_model", "default")
                if cm and cm != "default":
                    cmd += ["-m", cm]
                if has_shot:
                    cmd += ["-i", shot]
                cmd.extend(["--", full_prompt])
            elif b == "opencode":
                cmd = ["opencode", "run", "--archived", "-m", cfg.get("opencode_model", "opencode-go/deepseek-v4.1-flash")]
                if has_shot:
                    cmd += ["-f", shot]
                cmd.append(full_prompt)
            elif b == "claude":
                cmd = ["claude"]
                if has_shot:
                    cmd += ["--add-dir", "/tmp"]
                cmd += ["-p", full_prompt + (f"\nIMPORTANT: Inspect the screenshot image at {shot} before acting." if has_shot else "")]
                cm = cfg.get("claude_model", "default")
                if cm and cm != "default":
                    cmd += ["--model", cm]
            else:
                cmd = ["agy"]
                if has_shot:
                    cmd += ["--add-dir", "/tmp"]
                cmd += ["-p", full_prompt + (f"\nIMPORTANT: Inspect the screenshot image at {shot} before acting." if has_shot else "")]
            if not run_streaming_cli(cmd, ttl_s):
                break
    else:
        api_key = cfg.get("api_key") or os.environ.get("OMARCHY_GLIDE_API_KEY", "")
        if not api_key:
            print(f"Brak api_key w {CONFIG_FILE}", flush=True)
            return
        content = [{"type": "text", "text": full_prompt}]
        if has_shot:
            b64 = base64.b64encode(open(shot, "rb").read()).decode("ascii")
            content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}})
        body = {"model": cfg["model"], "temperature": 0.1, "messages": [{"role": "user", "content": content}]}
        req = urllib.request.Request(
            cfg["base_url"].rstrip("/") + "/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"]
        draws, said = [], None
        for line in text.splitlines():
            dbg("LINE: " + line.rstrip())
            if line.strip(): append_history(CURRENT_PROMPT, line.strip())
            msg = exec_line(line, draws, ttl_s)
            if msg: said = msg
        if not said:
            print("Gotowe", flush=True)

def main():
    args = sys.argv[1:]
    if not args or args[0] == "demo":
        set_overlay([
            {"type": "box", "x": 120, "y": 120, "w": 320, "h": 110, "badge": 1, "label": "Omarchy Glide"},
            {"type": "arrow", "x1": 450, "y1": 175, "x2": 580, "y2": 260},
            {"type": "point", "x": 600, "y": 270, "label": "Wskazanie"},
        ], 8)
        print("Demo narysowane na 8s.")
    elif args[0] == "clear":
        set_overlay([], 0)
        print("Wyczyszczono.")
    elif args[0] == "ask":
        run_task(" ".join(args[1:]))
    else:
        run_task(" ".join(args))

if __name__ == "__main__":
    main()
