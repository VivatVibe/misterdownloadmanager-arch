#!/usr/bin/env bash
# Install or update Mister Download Manager (Arch Linux ARM / Omarchy)
# from the latest automated GitHub Release in VivatVibe/misterdownloadmanager-arch.
set -euo pipefail

REPO="VivatVibe/misterdownloadmanager-arch"
ARCH="$(uname -m)"

echo "==> Checking latest release from ${REPO} (${ARCH})..."
API_JSON="$(curl -fsSL "https://api.github.com/repos/${REPO}/releases/latest")"

PKG_URL="$(printf '%s' "$API_JSON" | python3 -c "
import json, sys
d = json.load(sys.stdin)
for a in d.get('assets', []):
    if a['name'].endswith('-${ARCH}.pkg.tar.zst') or a['name'].endswith('-${ARCH}.pkg.tar.xz'):
        print(a['browser_download_url'])
        break
")"
SUM_URL="$(printf '%s' "$API_JSON" | python3 -c "
import json, sys
d = json.load(sys.stdin)
for a in d.get('assets', []):
    if a['name'] == 'SHA256SUMS.txt':
        print(a['browser_download_url'])
        break
")"

if [ -z "$PKG_URL" ]; then
  echo "No Arch package found for ${ARCH} in latest release of ${REPO}." >&2
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

PKG_FILE="$TMP/$(basename "$PKG_URL")"
echo "==> Downloading $(basename "$PKG_URL")..."
curl -fL --progress-bar "$PKG_URL" -o "$PKG_FILE"

if [ -n "$SUM_URL" ]; then
  echo "==> Verifying SHA-256 checksum..."
  curl -fsSL "$SUM_URL" -o "$TMP/SHA256SUMS.txt"
  (cd "$TMP" && sha256sum --ignore-missing -c SHA256SUMS.txt)
fi

echo "==> Installing with pacman..."
sudo pacman -U --needed "$PKG_FILE"
echo "==> Done! Launch 'Mister Download Manager' from your app launcher (Super + Space)."
