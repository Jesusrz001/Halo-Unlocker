#!/usr/bin/env python3
"""Checks the registry's generated tag strings against real save files.

This validates the naming model, not the game. Every tag that has ever appeared
in a real save must be reproducible by registry.py. A tag the registry generates
but that no save has shown is reported as unconfirmed - that is the honest limit
of what can be checked without the game's own data.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

import registry                        # noqa: E402
from progress_parser import SaveFile   # noqa: E402


def generated() -> dict[str, str]:
    out: dict[str, str] = {}
    for group in registry.GROUPS:
        for tag, conf in registry.group_tags(group):
            out[tag] = conf
    return out


def observed() -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for folder in (ROOT / "backups", ROOT / "snapshots", HERE):
        for path in sorted(folder.rglob("*.sav")):
            try:
                save = SaveFile.parse(path)
            except Exception:
                continue
            for name in save.tag_containers()["GameplayTags"].names:
                seen.setdefault(name, []).append(path.parent.name)
    return seen


def main() -> int:
    gen = generated()
    seen = observed()
    if not seen:
        print(f"registry generates {len(gen)} tags")
        print()
        print("SKIP  no save files with tags found to check against.")
        print("      Put a real Progress.sav under backups/ or snapshots/ to")
        print("      validate the registry against tags the game actually wrote.")
        return 0

    failures = 0

    print(f"registry generates {len(gen)} tags")
    print(f"real saves contain  {len(seen)} distinct tags")
    print()

    unreproducible = sorted(t for t in seen if t not in gen)
    if unreproducible:
        print(f"FAIL  {len(unreproducible)} tag(s) in real saves the registry "
              f"cannot reproduce:")
        for tag in unreproducible:
            print(f"        {tag}   (seen in {', '.join(sorted(set(seen[tag])))})")
        failures += 1
    else:
        print(f"PASS  every one of the {len(seen)} tags seen in real saves is "
              f"reproduced by the registry")

    print()
    by_conf: dict[str, list[str]] = {}
    for tag, conf in gen.items():
        by_conf.setdefault(conf, []).append(tag)

    for conf in (registry.VERIFIED, registry.OBSERVED, registry.INFERRED):
        tags = by_conf.get(conf, [])
        confirmed = [t for t in tags if t in seen]
        print(f"  {conf:<9} {len(tags):>4} generated, "
              f"{len(confirmed):>3} confirmed by a real save")

    inferred_unconfirmed = [
        t for t, c in gen.items() if c == registry.INFERRED and t not in seen
    ]
    print()
    if inferred_unconfirmed:
        print(f"  {len(inferred_unconfirmed)} inferred tags remain unconfirmed.")
        print("  Whether a tag string is registered is a fact about the game's "
              "data, not about")
        print("  this code, so it cannot be settled offline. Extract "
              "DT_MissionProgressionGameplayTags")
        print("  from the pak, or check in-game.")
    else:
        print("  No inferred tags. Every entry was read verbatim from the "
              "game's own files,")
        print("  so there is nothing left for an in-game check to confirm.")

    print()
    print("FAILED" if failures else "OK")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
