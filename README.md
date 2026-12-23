# Omarchy Glide

**A lightweight, voice-first desktop AI assistant for Omarchy (Arch Linux + Hyprland), inspired by OpenAI Skydive and Hyperglide.**

No cloud server, no extra accounts, no hardcoded API keys. Omarchy Glide works directly with the coding agent CLIs you already have installed (`Codex`, `OpenCode`, `Claude Code`, `Antigravity`) on both **x86_64** and **ARM64 (Apple Silicon / Asahi Linux)**.

![Omarchy Glide Logo Indicator](docs/logo.png)

## Features

- **Voice-first continuous session** — Press `SUPER + G`, speak naturally, and let the local RMS silence detector (`vad.py`) automatically end each phrase and hand it to your agent. Works seamlessly with **Superwhisper** (with automatic `wl-paste` clipboard fallback).
- **Zero-clutter Omarchy SVG indicator** — Pure official Omarchy vector logo (`4×` HiDPI supersampled) that automatically switches between white (on dark backgrounds) and black (on light backgrounds). Gently breathes while listening; traces a 60 FPS glowing "snake" border while working.
- **Interrupt & steer mid-task** — Left-click the logo while the agent is working to immediately stop it and speak a new instruction. Press `SUPER + G` again to toggle off instantly.
- **Live 60 FPS click-through overlay** — Draws corner-bracket highlights, numbered badges, flowing dashed beam arrows, and expanding click ripples without ever blocking your mouse or keyboard (`mask: Region {}`).
- **Native Chrome DOM control via zero-dependency CDP (`cdp.py`)** — Pure Python stdlib WebSocket client (no `playwright`, no `pip` packages) that reads visible interactive elements, clicks by semantic ID (`click #id`), and types cleanly using native Chromium compositor input (`Input.insertText` / `Input.dispatchKeyEvent`).
- **Full desktop control (Hyprland Lua + Wayland)** — Sees live screenshots (`grim`), discovers installed `.desktop` apps dynamically (no cache, works on any setup), switches workspaces, focuses windows, launches apps with smart waiting, performs real `ydotool` left-clicks, scrolls smoothly, and sends shortcuts via `wtype`.
- **12-step `look` loop across all CLI backends** — Up to 12 automatic steps per request (e.g. open site → wait → read DOM → click → type → verify) across `codex`, `opencode`, `claude`, and `agy`.
- **Multi-language neural TTS (`edge-tts` + `mpv`)** — 20-option voice dropdown in Settings (multiple languages plus `Auto (PL/EN)` and `Off`), expanded Polish/English auto-detection, and blocking playback so the agent never hears its own voice.
- **Auto-detected CLI agents & live models** — Only the CLIs actually installed on your machine appear in the monochrome Settings UI, with live model lists fetched directly from each tool.

## How Browser Control Works (CDP & Profile Seeding)

Modern Chromium (Chrome 136+) blocks `--remote-debugging-port` on the default user profile (`~/.config/google-chrome`) in GUI mode for security reasons. Omarchy Glide handles this transparently without modifying any global browser flags (`chrome-flags.conf` stays untouched):

1. **Dedicated CDP profile (`~/.config/omarchy-glide-chrome`)** — When the agent launches Chrome (via `open <url>` or `launch omarchy-launch-browser`) and port `9222` is not yet listening, it starts `google-chrome-stable` with `--remote-debugging-port=9222`, `--user-data-dir=~/.config/omarchy-glide-chrome`, and `--password-store=gnome-libsecret`.
2. **Automatic one-time profile seeding** — On the very first launch (if `~/.config/omarchy-glide-chrome/Default` does not exist yet), `_seed_cdp_profile()` copies `Local State` and `Default` from your existing `~/.config/google-chrome` profile while skipping heavy/lock folders (`Cache`, `Code Cache`, `GPUCache`, `GrShaderCache`, `ShaderCache`, `Service Worker`, `Singleton*`, `Crashpad`, `BrowserMetrics*`, `LOCK`). Your bookmarks, cookies, active logins, and keyring-backed passwords carry over automatically.
3. **Full tab awareness** — On every step, `agent.py` injects both `ACTIVE BROWSER TAB: <url>` (preferring the currently visible tab via `document.visibilityState === "visible"`) and `OPEN BROWSER TABS:` (titles and URLs of all open page tabs). This prevents unnecessary `ctrl+Tab` loops when referencing a repo or page in another tab.
4. **Reliable Draft.js / React input** — `click #id` routes straight to `cdp.py click <id>`, and `type <text>` routes straight to `cdp.py type <text>` using CDP's native **`Input.insertText`** (with **`Input.dispatchKeyEvent`** for `clear`). Unlike `execCommand` or `wtype`, native CDP input stays in sync with React/Draft.js editors (e.g. X.com) with no duplicated or stuck text. Outside the browser, Omarchy Glide seamlessly falls back to `ydotool` / `wtype`.

> Note: After the initial one-time copy, `~/.config/omarchy-glide-chrome` and `~/.config/google-chrome` evolve independently. Delete `~/.config/omarchy-glide-chrome` if you ever want to re-seed it from your main profile.

## How Desktop Control Works (Omarchy / Hyprland)

Outside the browser, Omarchy Glide controls the Wayland desktop directly using native tools:

1. **Vision (`grim`)** — Captures a fresh screenshot before every step (and after each `look` action) so the model always sees the current screen state.
2. **Window & workspace management (Hyprland Lua)** — Uses `hyprctl` with Hyprland's Lua dispatchers (`hl.dsp.focus({ workspace = N })`, `hl.dsp.focus({ window = "class:..." })`) to switch workspaces and focus windows.
3. **Dynamic app discovery** — Scans `.desktop` entries on the fly (no hardcoded app list or cache) so any app you install is immediately launchable by name.
4. **Input injection (`ydotool` & `wtype`)** — Performs real pointer left-clicks and smooth scrolling via `ydotool`, and sends keyboard shortcuts and modifier combos (e.g. `ctrl+t`, `ctrl+a`, `ctrl+End`) via `wtype`.
5. **Native UI accessibility (`elements.py`)** — Optionally reads the AT-SPI2 semantic element tree for native GTK/Qt applications.

## Settings UI

Open with **middle-click** on the logo, from the app drawer (**Omarchy Glide Settings**), or via `omarchy-glide settings`. Automatically adapts to Polish (`pl_*`) or English system locale.

![Omarchy Glide Settings](docs/settings.png)

- **Agent CLI** — Automatically shows only the supported CLIs installed on your machine (`Codex`, `OpenCode`, `Claude Code`, `Antigravity`).
- **Model** — Full live dropdown fetched directly from the selected CLI.
- **TTS Voice** — 20-option dropdown supporting `Auto (PL/EN)`, multiple languages & neural voices, or `Off`.
- **Overlay duration** — `5s`, `8s`, or `15s` TTL for highlight boxes, arrows, and click ripples.

## Requirements

- **Omarchy** / **Hyprland (Lua config)** on `x86_64` or `aarch64`
- Packages: `quickshell`, `grim`, `wtype`, `ydotool`, `imagemagick`, `wl-clipboard`, `mpv`, `pipewire` (`parec`), `python3`
- `superwhisper` (required for voice control via `SUPER + G`; CLI mode `omarchy-glide ask "..."` works without it)
- Optional: `uv tool install edge-tts` (for free multi-language neural TTS)
- At least one installed CLI agent: `codex`, `opencode`, `claude`, or `agy`

## Install

```bash
git clone https://github.com/ozz1ee-dev/omarchy-glide.git ~/Projects/omarchy-glide
cd ~/Projects/omarchy-glide
./install.sh
```

Enable the `ydotool` user service:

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
| `agent.py` | Streaming multi-step agent loop (up to 12 `look` steps), dynamic `.desktop` discovery, CDP profile seeding, Hyprland Lua dispatch, `ydotool`/`wtype` fallback |
| `cdp.py` | Zero-dependency Chrome DevTools Protocol client (`list`, `click`, `type`, `clear`, `open`, `url`, `tabs`) using native `Input.insertText` & `Input.dispatchKeyEvent` |
| `bar.qml` | Minimal `92×92` Omarchy SVG indicator with adaptive dark/light contrast, breathing/snake animations, and Superwhisper + VAD integration |
| `overlay.qml` | Pure click-through (`mask: Region {}`) 60 FPS `Canvas` overlay for ripples, beams, and highlight boxes |
| `settings.qml` | Monochrome B&W settings UI with dynamic CLI detection, live model dropdowns, and 20-option multi-language TTS selector |
| `speak.py` | Free neural TTS wrapper (`edge-tts` + `mpv`) with PL/EN auto-detection and configurable voice/off toggle |
| `list_models.py` | Live model discovery for installed CLI backends |
| `elements.py` | Optional AT-SPI2 semantic accessibility tree reader for native apps |
| `vad.py` | Local PipeWire RMS silence detector for hands-free continuous voice sessions |
| `check_bg.py` | Samples screen luminance under the orb to toggle white/black Omarchy logo |

## License

MIT — see [LICENSE](LICENSE).
