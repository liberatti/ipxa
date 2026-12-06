#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:?Usage: $0 <version> <release> <ubuntu_tag> <output_dir>}"
RELEASE="${2:?Usage: $0 <version> <release> <ubuntu_tag> <output_dir>}"
UBUNTU_TAG="${3:?Usage: $0 <version> <release> <ubuntu_tag> <output_dir>}"
OUTPUT_DIR="${4:?Usage: $0 <version> <release> <ubuntu_tag> <output_dir>}"

DEB_ARCH="$(dpkg --print-architecture)"
DEB_VERSION="${VERSION}-${RELEASE}~${UBUNTU_TAG}"
PKG_NAME="ipxa_${DEB_VERSION}_${DEB_ARCH}"
STAGING="/tmp/${PKG_NAME}"

rm -rf "$STAGING"
mkdir -p \
  "$STAGING/DEBIAN" \
  "$STAGING/opt/ipxa/static" \
  "$STAGING/opt/ipxa/templates" \
  "$STAGING/opt/ipxa/wheelhouse" \
  "$STAGING/var/lib/ipxa" \
  "$STAGING/lib/systemd/system" \
  "$OUTPUT_DIR"

cp -a *.py "$STAGING/opt/ipxa/"
cp -a api "$STAGING/opt/ipxa/"
cp -a config "$STAGING/opt/ipxa/"
cp -a requirements.txt "$STAGING/opt/ipxa/"
cp -a web/package.json "$STAGING/opt/ipxa/"
cp -a web/dist/* "$STAGING/opt/ipxa/static/"
cp -a web/dist/index.html "$STAGING/opt/ipxa/templates/"
install -m 0644 packaging/rpm/ipxa.service "$STAGING/lib/systemd/system/ipxa.service"

python3 -m pip wheel --no-cache-dir --wheel-dir "$STAGING/opt/ipxa/wheelhouse" -r requirements.txt

cat > "$STAGING/DEBIAN/control" <<EOF
Package: ipxa
Version: ${DEB_VERSION}
Section: net
Priority: optional
Architecture: ${DEB_ARCH}
Depends: python3, python3-venv, python3-pip, systemd
Maintainer: IPXA Maintainers <admin@local>
Description: High-Performance Threat Intelligence, GeoIP & RBL Orchestration Platform
 IPXA is a private-by-design platform for threat intelligence aggregation,
 providing IP reputation queries, GeoIP lookups, and orchestration for RBLs
 and allowlists.
EOF

cat > "$STAGING/DEBIAN/postinst" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

if ! getent group ipxa >/dev/null 2>&1; then
    groupadd --system ipxa
fi
if ! getent passwd ipxa >/dev/null 2>&1; then
    useradd --system --gid ipxa --home-dir /opt/ipxa --shell /usr/sbin/nologin --comment "IPXA service account" ipxa
fi

if [ ! -d /opt/ipxa/venv ]; then
    python3 -m venv /opt/ipxa/venv
fi
/opt/ipxa/venv/bin/pip install --no-index --find-links=/opt/ipxa/wheelhouse --no-cache-dir -q -r /opt/ipxa/requirements.txt

chown -R ipxa:ipxa /var/lib/ipxa

if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
    systemctl daemon-reload || true
    systemctl enable ipxa.service || true
fi
EOF
chmod 0755 "$STAGING/DEBIAN/postinst"

cat > "$STAGING/DEBIAN/prerm" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

if [ "${1:-}" = "remove" ] && command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
    systemctl stop ipxa.service || true
    systemctl disable ipxa.service || true
fi
EOF
chmod 0755 "$STAGING/DEBIAN/prerm"

cat > "$STAGING/DEBIAN/postrm" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
    systemctl daemon-reload || true
fi
EOF
chmod 0755 "$STAGING/DEBIAN/postrm"

dpkg-deb --build --root-owner-group "$STAGING" "$OUTPUT_DIR/${PKG_NAME}.deb"
rm -rf "$STAGING"
