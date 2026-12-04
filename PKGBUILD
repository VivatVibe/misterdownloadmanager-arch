# Maintainer: VivatVibe <https://github.com/VivatVibe/misterdownloadmanager-arch>
# Upstream: https://github.com/anefzaoui/misterdownloadmanager

pkgname=misterdownloadmanager
pkgver=0.6.0-pre.1.r20261204.ec3375d
pkgrel=1
_upstream_repo="anefzaoui/misterdownloadmanager"
_upstream_ref="ec3375d3d72309e8324a2b3fe6748478c17f6297"
pkgdesc='Fast, free, open-source download manager with multi-connection, torrents, and video downloads'
arch=('aarch64' 'x86_64')
url='https://github.com/anefzaoui/misterdownloadmanager'
license=('GPL-3.0-or-later')
depends=('gtk3' 'libglvnd' 'libxkbcommon' 'libxkbcommon-x11' 'ca-certificates')
makedepends=('cargo' 'git' 'ffmpeg')
optdepends=(
  'yt-dlp: download videos from web pages'
  'ffmpeg: merge high-quality video and audio streams'
)
options=('!debug')
source=(
  "misterdownloadmanager-${_upstream_ref}.tar.gz::https://github.com/${_upstream_repo}/archive/${_upstream_ref}.tar.gz"
  "misterdownloadmanager.desktop"
)
sha256sums=('SKIP' 'SKIP')

build() {
  cd "$srcdir/misterdownloadmanager-${_upstream_ref#v}"
  export PATH="$HOME/.cargo/bin:$PATH"

  # Enable BoringSSL browser-like connection automatically when cmake + clang are available;
  # otherwise build cleanly with rustls (--no-default-features).
  local app_flags=()
  if ! command -v cmake >/dev/null 2>&1 || ! command -v clang >/dev/null 2>&1; then
    app_flags=(--no-default-features)
  fi

  cargo build --release -p mdm-app "${app_flags[@]}"
  cargo build --release -p mdm-nmhost -p mdm-cli -p mdm-mcp
}

package() {
  cd "$srcdir/misterdownloadmanager-${_upstream_ref#v}"
  local bin="target/release"

  for p in misterdownloadmanager misterdownloadmanager-cli misterdownloadmanager-nmhost misterdownloadmanager-mcp; do
    install -Dm755 "$bin/$p" "$pkgdir/usr/bin/$p"
    strip --strip-all "$pkgdir/usr/bin/$p"
  done

  install -Dm644 "$srcdir/misterdownloadmanager.desktop" \
    "$pkgdir/usr/share/applications/misterdownloadmanager.desktop"

  mkdir -p "$pkgdir/usr/share/icons/hicolor/256x256/apps"
  ffmpeg -y -loglevel error -i "art/Mister Download Manager.png" -vf scale=256:256 \
    "$pkgdir/usr/share/icons/hicolor/256x256/apps/misterdownloadmanager.png"

  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
  install -Dm644 ATTRIBUTION.md "$pkgdir/usr/share/doc/$pkgname/ATTRIBUTION.md"

  # Register browser native messaging host manifests for system browsers.
  local manifests="$srcdir/manifests"
  rm -rf "$manifests"
  "$pkgdir/usr/bin/misterdownloadmanager-nmhost" --package-manifests "$manifests"
  if [ -d "$manifests" ]; then
    rm -rf "$manifests/usr/lib64"
    cp -a "$manifests/." "$pkgdir/"
  fi
}
