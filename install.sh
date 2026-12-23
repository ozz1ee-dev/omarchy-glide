#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications" "$HOME/.config/omarchy-glide"
install -m 755 "$REPO_DIR/bin/omarchy-glide" "$HOME/.local/bin/omarchy-glide"

cat > "$HOME/.local/share/applications/omarchy-glide-settings.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Omarchy Glide Settings
Exec=$HOME/.local/bin/omarchy-glide settings
Icon=$REPO_DIR/omarchy-white.svg
Terminal=false
Categories=Settings;Utility;
EOF

update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
# Enable AT-SPI2 accessibility tree in Chromium-based browsers so Omarchy Glide
# can click/type by semantic element IDs instead of guessing pixel coordinates.
enable_browser_a11y() {
  local conf="$1"
  local bin="$2"
  if [[ -f "$conf" ]] || command -v "$bin" >/dev/null 2>&1; then
    mkdir -p "$(dirname "$conf")"
    touch "$conf"
    for flag in "--force-renderer-accessibility" "--remote-debugging-port=9222"; do
      if ! grep -qxF -- "$flag" "$conf"; then
        [[ -s "$conf" && ! -f "${conf}.bak-omarchy-glide" ]] && cp "$conf" "${conf}.bak-omarchy-glide"
        printf "\n%s\n" "$flag" >> "$conf"
        echo "Enabled $flag in $conf (restart browser once if already running)"
      fi
    done
  fi
}
enable_browser_a11y "$HOME/.config/chrome-flags.conf" "google-chrome-stable"
enable_browser_a11y "$HOME/.config/chromium-flags.conf" "chromium"
enable_browser_a11y "$HOME/.config/brave-flags.conf" "brave"

echo "Installed! Bind in Hyprland (~/.config/hypr/bindings.lua):"
echo "  o.rebind(\"SUPER + G\", \"Omarchy Glide\", \"omarchy-glide bar\")"
