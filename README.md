# Omarchy Glide

**A lightweight, voice-first desktop AI assistant for Omarchy (Arch Linux + Hyprland), inspired by OpenAI Skydive and Hyperglide.**

No cloud server, no extra accounts, no hardcoded API keys. Omarchy Glide works directly with the coding agent CLIs you already have installed (`Codex`, `OpenCode`, `Claude Code`, `Antigravity`) on both **x86_64** and **ARM64 (Apple Silicon / Asahi Linux)**.

![Omarchy Glide Overlay Demo](docs/overlay-demo.png)

## Features

- **Voice-first continuous session** — Press `SUPER + G`, speak naturally, and let the local RMS silence detector (`vad.py`) automatically end each phrase and hand it to your agent. Works seamlessly with **Superwhisper** (with automatic `wl-paste` clipboard fallback).
- **Zero-clutter Omarchy SVG indicator** — Pure official Omarchy vector logo (`4×` HiDPI supersampled) that automatically switches between white (on dark backgrounds) and black (on light backgrounds). Gently breathes while listening; traces a 60 FPS glowing "snake" border while working.
- **Interrupt & steer mid-task** — Left-click the logo while the agent is working to immediately stop it and speak a new instruction. Press `SUPER + G` again to toggle off instantly.
- **Live 60 FPS click-through overlay** — Draws corner-bracket highlights, numbered badges, flowing dashed beam arrows, and expanding click ripples without ever blocking your mouse or keyboard (`mask: Region {}`).
- **Full desktop control (Hyprland Lua + Wayland)** — Sees live screenshots (`grim`), discovers installed `.desktop` apps dynamically (no cache, works on any setup), switches workspaces, focuses windows, launches apps with smart waiting, performs real `ydotool` left-clicks, scrolls smoothly, and types shortcuts via `wtype`.
- **Multi-step `look` loop** — Up to 4 automatic steps per request (e.g. open site → wait → read → click → answer) with a strict no-guessing rule.
- **Automatic bilingual TTS (PL / EN)** — Free neural speech via `edge-tts` + `mpv` (`pl-PL-ZofiaNeural` / `pl-PL-MarekNeural` / `en-GB-SoniaNeural`), with echo prevention so the agent never hears its own voice.
- **Auto-detected CLI agents & live models** — Only the CLIs actually installed on your machine appear in the monochrome Settings UI, with live model lists fetched directly from each tool.

## Settings UI

Open with **middle-click** on the logo, from the app drawer (**Omarchy Glide Settings**), or via `omarchy-glide settings`. Automatically adapts to Polish (`pl_*`) or English system locale.

![Omarchy Glide Settings](docs/settings.png)

## Requirements

- **Omarchy** / **Hyprland (Lua config)** on `x86_64` or `aarch64`
- Packages: `quickshell`, `grim`, `wtype`, `ydotool`, `imagemagick`, `wl-clipboard`, `mpv`, `pipewire` (`parec`), `python3`
- Optional: `superwhisper` (auto-detected), `uv tool install edge-tts` (for free PL/EN TTS)
- At least one installed CLI agent: `codex`, `opencode`, `claude`, or `agy`

## Install

```bash
git clone https://github.com/ozz1ee-dev/omarchy-glide.git ~/Projects/omarchy-glide
cd ~/Projects/omarchy-glide
./install.sh
```

Enable `ydotool` user service:

```bash
systemctl --user enable --now ydotool
```

Add the keybind to `~/.config/hypr/bindings.lua`:

```lua
o.rebind("SUPER + G", "Omarchy Glide", "omarchy-glide bar")
```

Then run `hyprctl reload`.

## Architecture

| File | Purpose |
| --- | --- |
| `bin/omarchy-glide` | CLI wrapper & instant `SUPER + G` toggle (`bar`, `settings`, `demo`, `clear`, `ask`, `stop`) |
| `bar.qml` | Minimal `92×92` Omarchy SVG orb with breathing/snake animations and Superwhisper + VAD hooks |
| `overlay.qml` | Pure click-through 60 FPS `Canvas` overlay (ripples, flowing arrows, corner brackets) |
| `settings.qml` | Pure monochrome B&W settings dialog (auto PL/EN, dynamic CLI & model dropdown, TTS, TTL) |
| `agent.py` | Streaming line-by-line desktop agent loop with dynamic `.desktop` discovery & Hyprland Lua actions |
| `list_models.py` | Live detector for installed CLIs (`claude`, `codex`, `opencode`, `agy`) and their models |
| `vad.py` | Zero-dependency RMS silence detector using `parec` |
| `speak.py` | Free neural PL/EN TTS via `edge-tts` + `mpv` |
| `check_bg.py` | Fast `80×80` luminance sampler behind the logo for automatic light/dark SVG switching |

## License

MIT — see [LICENSE](LICENSE).
