#!/usr/bin/env python3
"""Save-editing library for Halo: Campaign Evolved Progress.sav.

The CLI lives in unlock.py; this module is the engine behind it.

The skull list lives in registry.py, recovered from Blam.Skull.* literals in
HaloCampaignEvolved.exe; a save only lists the tags already unlocked.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import time
from pathlib import Path

import registry
from progress_parser import (
    FStr,
    PropertyList,
    SaveFile,
    SaveToolError,
    TagContainer,
)

TAG_PREFIX = registry.SKULL_PREFIX
UNLOCKED_PATH = "GameplayTags"
NOTIFIED_PATH = "NotifiedGameplayTags"

DEFAULT_SAVE = Path(os.path.expandvars(
    r"%LOCALAPPDATA%\Meteorite\Saved\SaveGames\Progress.sav"
))

KNOWN_SKULLS = registry.SKULLS


class UsageError(SaveToolError):
    pass


def friendly(leaf: str) -> str:
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", leaf)
    return re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", spaced)


def normalize(token: str) -> str:
    flat = re.sub(r"[^a-z0-9]", "", token.lower())
    for prefix in ("blamskull", "skull"):
        if flat.startswith(prefix) and len(flat) > len(prefix):
            flat = flat[len(prefix):]
            break
    return flat


_LOOKUP = {normalize(s): s for s in KNOWN_SKULLS}


def resolve(token: str) -> str:
    key = normalize(token)
    if key in _LOOKUP:
        return _LOOKUP[key]
    hits = [s for k, s in _LOOKUP.items() if key and key in k]
    if len(hits) == 1:
        return hits[0]
    if hits:
        raise UsageError(
            f"'{token}' is ambiguous; matches: {', '.join(sorted(hits))}"
        )
    raise UsageError(f"'{token}' is not a known skull (try list-skulls)")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def container(save: SaveFile, path: str) -> TagContainer:
    found = save.tag_containers().get(path)
    if found is None:
        raise SaveToolError(f"save has no tag container at '{path}'")
    return found


def verify_structure_unchanged(orig_bytes: bytes, new_bytes: bytes) -> None:
    orig = SaveFile.parse_bytes(orig_bytes)
    new = SaveFile.parse_bytes(new_bytes)

    orig_nodes = list(orig.walk())
    new_nodes = list(new.walk())
    if len(orig_nodes) != len(new_nodes):
        raise SaveToolError(
            f"property count changed: {len(orig_nodes)} -> {len(new_nodes)}"
        )

    for (opath, oprop), (npath, nprop) in zip(orig_nodes, new_nodes):
        if opath != npath:
            raise SaveToolError(f"property path changed: '{opath}' -> '{npath}'")
        if oprop.type_name.text != nprop.type_name.text:
            raise SaveToolError(f"type changed at '{opath}'")
        if isinstance(oprop.value, TagContainer):
            nprop.value.tags = list(oprop.value.tags)
        elif not isinstance(oprop.value, PropertyList):
            nprop.value = oprop.value

    if new.serialize() != orig_bytes:
        raise SaveToolError(
            "structural verification failed: restoring original values did not "
            "reproduce the original bytes"
        )


def game_running() -> list[str]:
    try:
        import subprocess
        out = subprocess.run(
            ["tasklist", "/fo", "csv", "/nh"],
            capture_output=True, text=True, timeout=30,
        ).stdout
    except Exception:
        return []
    hits = []
    for line in out.splitlines():
        name = line.split('","')[0].lstrip('"')
        if re.search(r"HaloCampaignEvolved|Meteorite", name, re.I):
            hits.append(name)
    return hits


def is_live_save(path: Path) -> bool:
    try:
        return path.resolve() == DEFAULT_SAVE.resolve()
    except OSError:
        return False


def write_save(path: Path, save: SaveFile, original: bytes, force: bool) -> None:
    if is_live_save(path) and not force:
        running = game_running()
        if running:
            raise UsageError(
                f"game appears to be running ({', '.join(running)}); "
                "close it first or pass --force"
            )

    new_bytes = save.serialize()
    if new_bytes == original:
        print("no change; save left untouched")
        return

    if SaveFile.parse_bytes(new_bytes).serialize() != new_bytes:
        raise SaveToolError("round-trip of modified save failed; refusing to write")
    verify_structure_unchanged(original, new_bytes)

    stamp = time.strftime("%Y%m%d-%H%M%SZ", time.gmtime())
    backup = path.with_suffix(path.suffix + f".bak.{stamp}")
    shutil.copy2(path, backup)

    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(new_bytes)
    if tmp.read_bytes() != new_bytes:
        tmp.unlink(missing_ok=True)
        raise SaveToolError("temp file readback mismatch; refusing to replace")
    os.replace(tmp, path)

    print(f"backup   {backup.name}")
    print(f"old      {sha256(original)}  ({len(original)} bytes)")
    print(f"new      {sha256(new_bytes)}  ({len(new_bytes)} bytes)")


def load(path: Path) -> tuple[SaveFile, bytes]:
    original = path.read_bytes()
    return SaveFile.parse_bytes(original), original


def skull_state(save: SaveFile) -> dict[str, bool]:
    unlocked = {
        t.text[len(TAG_PREFIX):]
        for t in container(save, UNLOCKED_PATH).tags
        if t.text.startswith(TAG_PREFIX)
    }
    state = {s: s in unlocked for s in KNOWN_SKULLS}
    for extra in sorted(unlocked - set(KNOWN_SKULLS)):
        state[extra] = True
    return state


def apply_toggle(save: SaveFile, leaves: list[str], enable: bool, notify: bool) -> None:
    unlocked = container(save, UNLOCKED_PATH)
    notified = container(save, NOTIFIED_PATH)

    for leaf in leaves:
        tag = f"{TAG_PREFIX}{leaf}"
        present = any(t.text == tag for t in unlocked.tags)
        if enable and not present:
            unlocked.tags.append(FStr.of(tag))
            if not notify and not any(t.text == tag for t in notified.tags):
                notified.tags.append(FStr.of(tag))
            print(f"  + {friendly(leaf)}")
        elif not enable and present:
            unlocked.tags = [t for t in unlocked.tags if t.text != tag]
            notified.tags = [t for t in notified.tags if t.text != tag]
            print(f"  - {friendly(leaf)}")
        else:
            print(f"  = {friendly(leaf)} (already {'on' if enable else 'off'})")
