# Mister Download Manager — Arch Linux ARM64 (`aarch64`) Auto-Synced Package

Automated Arch Linux ARM64 (`aarch64`) / Omarchy packaging and native ARM64 builds for **[Mister Download Manager](https://github.com/anefzaoui/misterdownloadmanager)** (GPL-3.0-or-later).

## Quick Install / Update (Omarchy & Arch Linux ARM)

```bash
curl -fsSL https://raw.githubusercontent.com/VivatVibe/misterdownloadmanager-arch/main/install.sh | bash
```

Or build locally with `makepkg`:

```bash
git clone https://github.com/VivatVibe/misterdownloadmanager-arch.git
cd misterdownloadmanager-arch
makepkg -si
```

After installation, launch **Mister Download Manager** from the app launcher (`Super + Space`) or run `misterdownloadmanager` / `misterdownloadmanager-cli`.

## Automatic Upstream Sync

A GitHub Actions workflow ([`.github/workflows/sync-upstream.yml`](.github/workflows/sync-upstream.yml)) checks [`anefzaoui/misterdownloadmanager`](https://github.com/anefzaoui/misterdownloadmanager) every **6 hours**:

1. **When upstream publishes an official release containing `linux-arm64.tar.gz` (`v0.6.0+`):** downloads the official upstream ARM64 release tarball, verifies its SHA-256 checksum against upstream's `SHA256SUMS.txt`, repackages it into a `pacman`-ready `.pkg.tar.zst`, updates `PKGBUILD` & `upstream.json`, and publishes a GitHub Release automatically.
2. **When upstream's latest release does not yet include `linux-arm64` (e.g. `v0.5.2`) or when syncing `main`:** compiles Mister Download Manager natively on GitHub's `ubuntu-24.04-arm` runner, runs upstream's `smoke.py` verification, builds `misterdownloadmanager-<ver>-aarch64.pkg.tar.zst` and `MisterDownloadManager-<ver>-linux-arm64.tar.gz`, and publishes a new GitHub Release automatically.

## Package Contents

- `/usr/bin/misterdownloadmanager` (GUI desktop app)
- `/usr/bin/misterdownloadmanager-cli` (CLI tool)
- `/usr/bin/misterdownloadmanager-nmhost` (Browser extension native messaging host)
- `/usr/bin/misterdownloadmanager-mcp` (MCP server)
- `/usr/share/applications/misterdownloadmanager.desktop`
- `/usr/share/icons/hicolor/256x256/apps/misterdownloadmanager.png`
- System native messaging host manifests for Chrome, Chromium, Edge, and Firefox

## License

Mister Download Manager is copyright Ahmed Nefzaoui and licensed under the **GNU General Public License v3.0 or later** (`GPL-3.0-or-later`). Packaging scripts in this repository follow the same license.
