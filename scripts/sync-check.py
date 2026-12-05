#!/usr/bin/env python3
"""Check anefzaoui/misterdownloadmanager for new releases or main-branch updates.

Outputs GitHub Actions step outputs (if GITHUB_OUTPUT is set) and optionally
updates upstream.json and PKGBUILD in place.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

UPSTREAM_REPO = "anefzaoui/misterdownloadmanager"


def gh_get(path: str):
    url = f"https://api.github.com/{path.lstrip('/')}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "misterdownloadmanager-arch-sync",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sanitize_pkgver(ver: str) -> str:
    """Convert an upstream version (e.g. '0.6.0-pre.1') to a valid pacman pkgver.

    Arch Linux forbids '-', ':', '/', and whitespace in pkgver. Attaching
    prerelease tags directly to the numeric version (e.g. '0.6.0-pre.1' ->
    '0.6.0pre1') keeps vercmp ordering intact (0.6.0pre1 < 0.6.0).
    """
    v = ver.strip()
    v = re.sub(r"-([A-Za-z]+)\.(\d+)", r"\1\2", v)
    v = re.sub(r"-([A-Za-z])", r"\1", v)
    v = re.sub(r"[^A-Za-z0-9._+]+", ".", v)
    v = re.sub(r"\.{2,}", ".", v).strip(".")
    if not v:
        raise ValueError(f"Invalid upstream version for pkgver: {ver!r}")
    return v


def get_cargo_version(ref: str) -> str:
    url = f"https://raw.githubusercontent.com/{UPSTREAM_REPO}/{ref}/Cargo.toml"
    req = urllib.request.Request(url, headers={"User-Agent": "misterdownloadmanager-arch-sync"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        text = resp.read().decode("utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if not m:
        raise RuntimeError(f"Could not find version in Cargo.toml at {ref}")
    return m.group(1)


def write_outputs(outputs: dict):
    out_path = os.environ.get("GITHUB_OUTPUT")
    if out_path:
        with open(out_path, "a", encoding="utf-8") as f:
            for k, v in outputs.items():
                f.write(f"{k}={v}\n")
    for k, v in outputs.items():
        print(f"{k}={v}")


def update_pkgbuild(pkgbuild_path: str, pkgver: str, pkgrel: int, ref: str):
    with open(pkgbuild_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"^pkgver=.*$", f"pkgver={pkgver}", text, flags=re.MULTILINE)
    text = re.sub(r"^pkgrel=.*$", f"pkgrel={pkgrel}", text, flags=re.MULTILINE)
    text = re.sub(r'^_upstream_ref=.*$', f'_upstream_ref="{ref}"', text, flags=re.MULTILINE)
    with open(pkgbuild_path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["auto", "release", "main"], default="auto")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--root", default=".")
    parser.add_argument("--set-release", default="")
    parser.add_argument("--set-commit", default="")
    parser.add_argument("--set-target-ref", default="")
    parser.add_argument("--set-pkgver", default="")
    parser.add_argument("--set-pkgrel", type=int, default=0)
    parser.add_argument("--set-source-mode", default="")
    args = parser.parse_args()

    state_path = os.path.join(args.root, "upstream.json")
    pkgbuild_path = os.path.join(args.root, "PKGBUILD")

    with open(state_path, "r", encoding="utf-8") as f:
        state = json.load(f)

    # Allow CI to apply the exact pinned outputs produced by the check job so
    # upstream commits pushed mid-build cannot cause state/artifact drift.
    if args.apply and args.set_pkgver and args.set_target_ref:
        state["upstream_release"] = args.set_release or state.get("upstream_release", "")
        state["upstream_commit"] = args.set_commit or state.get("upstream_commit", "")
        state["pkgver"] = args.set_pkgver
        state["pkgrel"] = args.set_pkgrel or 1
        state["source_mode"] = args.set_source_mode or state.get("source_mode", "source")
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
            f.write("\n")
        update_pkgbuild(pkgbuild_path, state["pkgver"], state["pkgrel"], args.set_target_ref)
        return

    latest_rel = gh_get(f"repos/{UPSTREAM_REPO}/releases/latest")
    rel_tag = latest_rel["tag_name"]
    rel_ver = rel_tag.lstrip("v")
    rel_assets = [a["name"] for a in latest_rel.get("assets", [])]
    arm64_tarball = f"MisterDownloadManager-{rel_ver}-linux-arm64.tar.gz"
    has_upstream_arm64 = arm64_tarball in rel_assets

    main_commit = gh_get(f"repos/{UPSTREAM_REPO}/commits/main")
    main_sha = main_commit["sha"]
    main_date = main_commit["commit"]["committer"]["date"][:10].replace("-", "")

    # Decide what to sync:
    # 1. If a new upstream release tag exists AND (mode != main): prefer the official release!
    #    - If it already includes linux-arm64.tar.gz (v0.6.0+), repackage official upstream binaries.
    #    - Otherwise build that release (or main if ARM64 fixes are on main).
    # 2. If latest upstream release still has no linux-arm64 asset (e.g. v0.5.2), or mode == main:
    #    track upstream main commits so ARM64 users stay up-to-date automatically!
    new_release = rel_tag != state.get("upstream_release")
    new_main = main_sha != state.get("upstream_commit")

    use_release = False
    if args.mode == "release":
        use_release = True
    elif args.mode == "main":
        use_release = False
    else:
        if has_upstream_arm64:
            use_release = True
        else:
            use_release = False

    if use_release:
        needs_update = args.force or new_release or (state.get("source_mode") != "release")
        target_ref = rel_tag
        pkgver = sanitize_pkgver(rel_ver)
        source_mode = "release" if has_upstream_arm64 else "source"
        release_tag = f"v{pkgver}"
    else:
        needs_update = args.force or new_main
        target_ref = main_sha
        cargo_ver = sanitize_pkgver(get_cargo_version(main_sha))
        pkgver = f"{cargo_ver}.r{main_date}.{main_sha[:7]}"
        source_mode = "source"
        release_tag = f"v{pkgver}"

    pkgrel = 1
    if pkgver == state.get("pkgver") and args.force:
        pkgrel = int(state.get("pkgrel", 1)) + 1

    if args.apply and needs_update:
        state["upstream_release"] = rel_tag
        state["upstream_commit"] = main_sha
        state["pkgver"] = pkgver
        state["pkgrel"] = pkgrel
        state["source_mode"] = source_mode
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
            f.write("\n")
        update_pkgbuild(pkgbuild_path, pkgver, pkgrel, target_ref)

    write_outputs({
        "needs_update": "true" if needs_update else "false",
        "upstream_release": rel_tag,
        "upstream_commit": main_sha,
        "target_ref": target_ref,
        "pkgver": pkgver,
        "pkgrel": str(pkgrel),
        "source_mode": source_mode,
        "release_tag": release_tag,
        "arm64_tarball": arm64_tarball if has_upstream_arm64 else "",
    })


if __name__ == "__main__":
    main()
