#!/usr/bin/env python3
"""Asserts parse -> serialize is byte-identical for every save we can find."""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

from progress_parser import SaveFile  # noqa: E402

SEARCH_DIRS = [ROOT / "snapshots", ROOT / "backups", HERE]


def first_difference(a: bytes, b: bytes) -> str:
    if len(a) != len(b):
        detail = f"length {len(a)} -> {len(b)}"
    else:
        detail = "same length"
    for i in range(min(len(a), len(b))):
        if a[i] != b[i]:
            lo = max(0, i - 8)
            return (
                f"{detail}; first diff at 0x{i:x}: "
                f"{a[i]:02x} != {b[i]:02x}\n"
                f"    original: {a[lo:i + 8].hex(' ')}\n"
                f"    rewritten: {b[lo:i + 8].hex(' ')}"
            )
    return detail


def collect() -> list[Path]:
    found: list[Path] = []
    for root in SEARCH_DIRS:
        if root.is_dir():
            found.extend(sorted(root.rglob("*.sav")))
    return found


def main() -> int:
    targets = collect()
    if not targets:
        print("no .sav files found to check", file=sys.stderr)
        return 2

    failures = 0
    asserted = 0
    for path in targets:
        try:
            rel = path.relative_to(ROOT)
        except ValueError:
            rel = path
        supported = path.name.lower().startswith(("progress", "fixture"))
        original = path.read_bytes()
        try:
            save = SaveFile.parse(path)
            rewritten = save.serialize()
        except Exception as exc:
            if not supported:
                print(f"INFO  {rel}  not a Progress save; {type(exc).__name__}: {exc}")
                continue
            print(f"FAIL  {rel}\n    {type(exc).__name__}: {exc}")
            failures += 1
            continue

        label = "PASS" if supported else "INFO"
        if rewritten != original:
            print(f"{'FAIL' if supported else 'INFO'}  {rel}\n    {first_difference(original, rewritten)}")
            if supported:
                failures += 1
            continue

        tags = sum(len(tc.tags) for tc in save.tag_containers().values())
        print(f"{label}  {rel}  ({len(original)} bytes, {tags} tags)")
        if supported:
            asserted += 1

    print()
    print(f"{asserted}/{asserted + failures} Progress saves byte-identical")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
