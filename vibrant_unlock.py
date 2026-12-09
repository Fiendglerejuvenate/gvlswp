#!/usr/bin/env python3
# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""
vibrant_unlock.py — Unlock "Vibrant Visuals" in Minecraft Bedrock on Linux
(mcpelauncher / minecraft-linux) by whitelisting your GPU in the device tier list.

Minecraft Bedrock ships a device compatibility list at:
    <version>/assets/assets/tiers.bin
which is really a base64-encoded JSON:
    { "gpu": { "<GL_RENDERER string>": { "tier": <1-5>, "hash": <int> }, ... } }

Vibrant Visuals is enabled for tier >= 4. Because mcpelauncher runs the *Android*
build of the game, that list only contains mobile GPUs (Adreno, Mali, PowerVR,
Xclipse ...). Desktop cards (AMD/NVIDIA/Intel via Mesa) are absent, so the game
falls back to "unsupported" and greys the option out.

The game matches your GPU by its GL_RENDERER string (the JSON key). This tool
detects that string and inserts an entry with tier 5, unlocking the feature.
No third-party binary is downloaded; only your own game file is edited, with a
one-time backup at tiers.bin.original.

Usage:
    python3 vibrant_unlock.py                 # autodetect version + renderer, patch
    python3 vibrant_unlock.py --dry-run       # show what would change, write nothing
    python3 vibrant_unlock.py --all-versions  # patch every installed version
    python3 vibrant_unlock.py --renderer "AMD Radeon RX 9060 XT (radeonsi, ...)"
    python3 vibrant_unlock.py --tier 5
    python3 vibrant_unlock.py --restore       # revert from the .original backup

This is an unofficial, community workaround. Use at your own risk.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# Known mcpelauncher data roots (Flatpak first, then native/AppImage).
VERSIONS_DIRS = [
    Path.home() / ".var/app/io.mrarm.mcpelauncher/data/mcpelauncher/versions",
    Path.home() / ".local/share/mcpelauncher/versions",
]

TIER_ENABLING_VIBRANT = 4  # tier >= 4 unlocks Vibrant Visuals in-game


def log(msg: str) -> None:
    print(msg, flush=True)


def find_versions_dir() -> Path | None:
    for d in VERSIONS_DIRS:
        if d.is_dir():
            return d
    return None


def list_tiers_files(versions_dir: Path, all_versions: bool) -> list[Path]:
    """Return tiers.bin paths. Newest version first."""
    candidates = sorted(
        versions_dir.glob("*/assets/assets/tiers.bin"),
        key=lambda p: p.parts,  # version folder name sorts reasonably for x.y.z
        reverse=True,
    )
    if not candidates:
        return []
    return candidates if all_versions else [candidates[0]]


def detect_renderer() -> str | None:
    """Best-effort GL_RENDERER detection using common Mesa utilities."""
    probes = [
        # es2_info reports the GLES renderer, closest to what the Android game sees.
        (["es2_info"], r"GL_RENDERER:\s*(.+)"),
        (["glxinfo"], r"OpenGL renderer string:\s*(.+)"),
        (["glxinfo", "-B"], r"Device:\s*(.+)"),
    ]
    for cmd, pattern in probes:
        try:
            out = subprocess.run(
                cmd, capture_output=True, text=True, timeout=15
            ).stdout
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
        m = re.search(pattern, out)
        if m:
            return m.group(1).strip()
    return None


def renderer_variants(renderer: str) -> list[str]:
    """
    Return the exact renderer plus a couple of tolerant variants, so a driver or
    kernel version bump inside the string is less likely to silently disable it.
    Order matters only for readability; all are inserted.
    """
    variants = [renderer]
    # Short form: drop the parenthetical "(radeonsi, gfx1200, ..., Mesa 25.x)".
    short = re.sub(r"\s*\(.*\)\s*$", "", renderer).strip()
    if short and short != renderer:
        variants.append(short)
    return variants


def load_tiers(path: Path) -> dict:
    text = base64.b64decode(path.read_bytes()).decode("utf-8")
    data = json.loads(text)
    if "gpu" not in data or not isinstance(data["gpu"], dict):
        raise ValueError("unexpected tiers.bin structure (no 'gpu' map)")
    return data


def save_tiers(path: Path, data: dict) -> int:
    encoded = base64.b64encode(json.dumps(data, ensure_ascii=False).encode("utf-8"))
    path.write_bytes(encoded)
    return len(encoded)


def backup_once(path: Path) -> Path:
    bak = path.with_suffix(path.suffix + ".original")
    if not bak.exists():
        shutil.copy2(path, bak)
        log(f"  backup created: {bak}")
    else:
        log(f"  backup already exists: {bak}")
    return bak


def restore(path: Path) -> bool:
    bak = path.with_suffix(path.suffix + ".original")
    if not bak.exists():
        log(f"  no backup found for {path}")
        return False
    shutil.copy2(bak, path)
    log(f"  restored {path} from backup")
    return True


def patch_file(path: Path, renderers: list[str], tier: int, dry_run: bool) -> bool:
    log(f"\n[{path}]")
    try:
        data = load_tiers(path)
    except Exception as e:  # noqa: BLE001
        log(f"  ERROR reading: {e}")
        return False

    gpu = data["gpu"]
    tiers_present = sorted({v.get("tier") for v in gpu.values() if isinstance(v, dict)})
    log(f"  existing entries: {len(gpu)} | tiers present: {tiers_present}")

    to_add = [name for name in renderers if name not in gpu]
    if not to_add:
        log("  nothing to add (all renderer variants already present)")
        return True

    for name in to_add:
        gpu[name] = {"tier": tier, "hash": 2147483646}  # hash unused for name-keyed match
    log(f"  {'WOULD ADD' if dry_run else 'added'} (tier {tier}): " + ", ".join(to_add))

    if dry_run:
        log("  dry-run: no changes written")
        return True

    backup_once(path)
    size = save_tiers(path, data)
    log(f"  wrote patched tiers.bin ({size} bytes)")
    return True


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Unlock Vibrant Visuals in Minecraft Bedrock on Linux (mcpelauncher).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--renderer", help="GL_RENDERER string to whitelist (default: autodetect)")
    p.add_argument("--tier", type=int, default=5, choices=range(1, 6),
                   help="tier to assign (>=4 unlocks Vibrant Visuals; default 5)")
    p.add_argument("--all-versions", action="store_true",
                   help="patch every installed version, not just the newest")
    p.add_argument("--version-dir", type=Path,
                   help="override the mcpelauncher 'versions' directory")
    p.add_argument("--dry-run", action="store_true",
                   help="show what would change without writing")
    p.add_argument("--restore", action="store_true",
                   help="restore tiers.bin from the .original backup and exit")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    versions_dir = args.version_dir or find_versions_dir()
    if not versions_dir or not versions_dir.is_dir():
        log("ERROR: could not find mcpelauncher 'versions' directory.")
        log("Searched:")
        for d in VERSIONS_DIRS:
            log(f"  {d}")
        log("Pass it explicitly with --version-dir /path/to/versions")
        return 2

    files = list_tiers_files(versions_dir, args.all_versions)
    if not files:
        log(f"ERROR: no tiers.bin found under {versions_dir}")
        log("Launch the game at least once so the version is downloaded/extracted.")
        return 2

    if args.restore:
        ok = all(restore(f) for f in files)
        log("\nDone. Fully close and reopen the game.")
        return 0 if ok else 1

    renderer = args.renderer or detect_renderer()
    if not renderer:
        log("ERROR: could not autodetect your GPU renderer string.")
        log("Install mesa-utils/mesa-demos, or pass it manually:")
        log('  python3 vibrant_unlock.py --renderer "AMD Radeon RX ... (radeonsi, ...)"')
        return 2

    renderers = renderer_variants(renderer)
    log(f"GPU renderer: {renderer}")
    if len(renderers) > 1:
        log(f"Also adding short variant: {renderers[1]}")
    if args.tier < TIER_ENABLING_VIBRANT:
        log(f"NOTE: tier {args.tier} is below {TIER_ENABLING_VIBRANT}; "
            "Vibrant Visuals may stay greyed out.")

    ok = all(patch_file(f, renderers, args.tier, args.dry_run) for f in files)

    log("\nDone." if not args.dry_run else "\nDry-run complete.")
    log("Next: fully close the game AND launcher, reopen, create a new world,")
    log("enable the graphics toggle under Experiments, then set")
    log("Settings > Video > Mode > Vibrant Visuals.")
    log("Re-run this after a game update (new version folder) or a GPU driver/kernel update.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
