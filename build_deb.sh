#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION="0.1.0"
PKG_NAME="ghelper-linux_${VERSION}_all"
BUILD_ROOT="$SCRIPT_DIR/build/$PKG_NAME"

rm -rf "$BUILD_ROOT"
mkdir -p "$BUILD_ROOT/DEBIAN"
mkdir -p "$BUILD_ROOT/usr/lib/python3/dist-packages"
mkdir -p "$BUILD_ROOT/usr/bin"
mkdir -p "$BUILD_ROOT/usr/libexec"
mkdir -p "$BUILD_ROOT/etc/udev/rules.d"
mkdir -p "$BUILD_ROOT/usr/share/polkit-1/actions"
mkdir -p "$BUILD_ROOT/usr/share/applications"
mkdir -p "$BUILD_ROOT/usr/share/icons/hicolor/scalable/apps"

cp -r "$SCRIPT_DIR/ghelper_linux" "$BUILD_ROOT/usr/lib/python3/dist-packages/"

cat > "$BUILD_ROOT/usr/bin/ghelper" <<'EOF'
#!/usr/bin/env python3
import sys
from ghelper_linux.app import main
sys.exit(main())
EOF
chmod 755 "$BUILD_ROOT/usr/bin/ghelper"

install -m644 "$SCRIPT_DIR/packaging/99-ghelper-asus.rules" "$BUILD_ROOT/etc/udev/rules.d/99-ghelper-asus.rules"
install -m755 "$SCRIPT_DIR/packaging/ghelper-priv-helper" "$BUILD_ROOT/usr/libexec/ghelper-priv-helper"
install -m644 "$SCRIPT_DIR/packaging/com.ghelper.linux.policy" "$BUILD_ROOT/usr/share/polkit-1/actions/com.ghelper.linux.policy"
install -m644 "$SCRIPT_DIR/packaging/com.ghelper.linux.desktop" "$BUILD_ROOT/usr/share/applications/com.ghelper.linux.desktop"
install -m644 "$SCRIPT_DIR/packaging/ghelper.svg" "$BUILD_ROOT/usr/share/icons/hicolor/scalable/apps/ghelper.svg"

install -m644 "$SCRIPT_DIR/packaging/debian/control" "$BUILD_ROOT/DEBIAN/control"
install -m755 "$SCRIPT_DIR/packaging/debian/postinst" "$BUILD_ROOT/DEBIAN/postinst"
install -m755 "$SCRIPT_DIR/packaging/debian/postrm" "$BUILD_ROOT/DEBIAN/postrm"

mkdir -p "$SCRIPT_DIR/dist"
dpkg-deb --build --root-owner-group "$BUILD_ROOT" "$SCRIPT_DIR/dist/${PKG_NAME}.deb"
echo "Built package: $SCRIPT_DIR/dist/${PKG_NAME}.deb"
