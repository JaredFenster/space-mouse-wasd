#!/bin/bash
# Install (or update) the Fusion add-in for the current user (macOS).
set -e
cd "$(dirname "$0")"
API_DIR="$HOME/Library/Application Support/Autodesk/Autodesk Fusion/API"
LEGACY_API_DIR="$HOME/Library/Application Support/Autodesk/Autodesk Fusion 360/API"
if [ ! -d "$API_DIR" ] && [ -d "$LEGACY_API_DIR" ]; then
    API_DIR="$LEGACY_API_DIR"
fi
DEST="$API_DIR/AddIns/SpaceMouseWASD"
mkdir -p "$DEST"
cp -R addin/SpaceMouseWASD/. "$DEST"
echo "Add-in installed to:"
echo "  $DEST"
echo
echo "This user folder survives Fusion updates. Reinstall only to update SpaceMouse WASD."
echo "For a custom Add-Ins location, add the folder above in Scripts and Add-Ins once."
echo "Enable Run on Startup."
echo
echo "Restart Fusion (or Shift+S > Add-Ins > SpaceMouseWASD > Run)."
