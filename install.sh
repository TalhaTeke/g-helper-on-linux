#!/usr/bin/env bash
set -euo pipefail

# Debian / Ubuntu / Pop!_OS / Mint installer for G-Helper Linux
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "[1/4] Installing system dependencies via apt..."
sudo apt-get update
sudo apt-get install -y python3 python3-pyqt6 python3-pip policykit-1 psmisc || \
  sudo apt-get install -y python3 python3-pyqt6 python3-pip polkitd psmisc

echo "[2/4] Installing ghelper-linux Python package..."
sudo pip3 install --break-system-packages --no-deps "$SCRIPT_DIR" || \
  sudo pip3 install --no-deps "$SCRIPT_DIR"

echo "[3/4] Installing udev rules, PolicyKit helper, and desktop entry..."
sudo install -Dm644 "$SCRIPT_DIR/packaging/99-ghelper-asus.rules" /etc/udev/rules.d/99-ghelper-asus.rules
sudo install -Dm755 "$SCRIPT_DIR/packaging/ghelper-priv-helper" /usr/libexec/ghelper-priv-helper
sudo install -Dm644 "$SCRIPT_DIR/packaging/com.ghelper.linux.policy" /usr/share/polkit-1/actions/com.ghelper.linux.policy
sudo install -Dm644 "$SCRIPT_DIR/packaging/com.ghelper.linux.desktop" /usr/share/applications/com.ghelper.linux.desktop
sudo install -Dm644 "$SCRIPT_DIR/packaging/ghelper.svg" /usr/share/icons/hicolor/scalable/apps/ghelper.svg

echo "[4/4] Adding current user to plugdev group & reloading udev..."
if getent group plugdev >/dev/null 2>&1; then
  sudo usermod -aG plugdev "$USER" || true
fi
sudo udevadm control --reload-rules || true
sudo udevadm trigger || true

echo "Done! Run 'ghelper' or launch G-Helper from your application menu."
echo "Note: If you were newly added to the 'plugdev' group, log out and log back in once."
