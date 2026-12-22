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
echo "Installed! Bind in Hyprland (~/.config/hypr/bindings.lua):"
echo "  o.rebind(\"SUPER + G\", \"Omarchy Glide\", \"omarchy-glide bar\")"
