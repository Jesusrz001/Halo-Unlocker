#!/usr/bin/env python3
"""Enables or disables the Halo: Campaign Evolved debug menu.

The debug menu is switched on by six keys in a Game.ini the game does not ship:

    %LOCALAPPDATA%\\Meteorite\\Saved\\Config\\Windows\\Game.ini

The file is marked read-only afterwards, otherwise the game rewrites it on exit
and the setting is lost. Any other sections in the file are preserved verbatim.
"""

from __future__ import annotations

import os
import shutil
import stat
import time
from pathlib import Path

DEFAULT_GAME_INI = Path(os.path.expandvars(
    r"%LOCALAPPDATA%\Meteorite\Saved\Config\Windows\Game.ini"
))

SECTION = "[/Script/Meteorite.DebugMenuSettings]"

KEYS = [
    "bEnableDebugMenuDefaultShipping",
    "bEnableDebugMenuBetaShipping",
    "bEnableDebugMenuReleaseShipping",
    "bEnableDebugMenuDefaultNonShipping",
    "bEnableDebugMenuBetaNonShipping",
    "bEnableDebugMenuReleaseNonShipping",
]

ON = "on"
OFF = "off"
MISSING = "missing"


class DebugMenuError(Exception):
    pass


def _disabled_twin(path: Path) -> Path:
    return path.with_name(path.name + ".disabled")


def _split_sections(text: str) -> list[tuple[str | None, list[str]]]:
    blocks: list[tuple[str | None, list[str]]] = []
    current: str | None = None
    lines: list[str] = []
    for line in text.splitlines():
        if line.strip().startswith("["):
            blocks.append((current, lines))
            current, lines = line.strip(), []
        else:
            lines.append(line)
    blocks.append((current, lines))
    return blocks


def read_state(path: Path = DEFAULT_GAME_INI) -> str:
    if not path.is_file():
        return MISSING
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    for header, lines in _split_sections(text):
        if header != SECTION:
            continue
        enabled = {
            k.strip(): v.strip().lower()
            for k, _, v in (line.partition("=") for line in lines)
            if k.strip()
        }
        if any(enabled.get(k) == "true" for k in KEYS):
            return ON
    return OFF


def describe(path: Path = DEFAULT_GAME_INI) -> str:
    state = read_state(path)
    if state == ON:
        return "on"
    twin = _disabled_twin(path)
    if state == MISSING and twin.is_file():
        return "off (Game.ini.disabled present)"
    if state == MISSING:
        return "off (no Game.ini)"
    return "off"


def _clear_readonly(path: Path) -> bool:
    if not path.exists():
        return False
    was = not os.access(path, os.W_OK)
    if was:
        path.chmod(path.stat().st_mode | stat.S_IWRITE)
    return was


def _set_readonly(path: Path) -> None:
    path.chmod(path.stat().st_mode & ~stat.S_IWRITE)


def _backup(path: Path, backup_dir: Path | None) -> Path | None:
    if not path.is_file():
        return None
    stamp = time.strftime("%Y%m%d-%H%M%SZ", time.gmtime())
    if backup_dir:
        backup_dir.mkdir(parents=True, exist_ok=True)
        dest = backup_dir / f"Game.ini.bak.{stamp}"
    else:
        dest = path.with_name(f"Game.ini.bak.{stamp}")
    _clear_readonly(path)
    shutil.copy2(path, dest)
    return dest


def _render(blocks: list[tuple[str | None, list[str]]], enable: bool) -> str:
    out: list[str] = []
    for header, lines in blocks:
        if header == SECTION:
            continue
        if header is not None:
            out.append(header)
        out.extend(lines)
    while out and not out[-1].strip():
        out.pop()

    if enable:
        if out:
            out.append("")
        out.append(SECTION)
        out.extend(f"{k}=True" for k in KEYS)

    return "\n".join(out).lstrip("\n") + "\n"


def set_state(
    enable: bool,
    path: Path = DEFAULT_GAME_INI,
    backup_dir: Path | None = None,
) -> dict:
    twin = _disabled_twin(path)
    if not path.is_file() and twin.is_file():
        _clear_readonly(twin)
        twin.rename(path)

    before = describe(path)
    backup = _backup(path, backup_dir)

    text = path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""
    blocks = _split_sections(text)
    new_text = _render(blocks, enable)

    path.parent.mkdir(parents=True, exist_ok=True)
    _clear_readonly(path)

    if not enable and not new_text.strip():
        path.unlink(missing_ok=True)
    else:
        path.write_text(new_text, encoding="utf-8")
        if enable:
            _set_readonly(path)

    after = describe(path)
    if enable and after != "on":
        raise DebugMenuError("wrote Game.ini but the debug menu still reads as off")

    return {
        "before": before,
        "after": after,
        "path": str(path),
        "backup": str(backup) if backup else None,
        "read_only": enable,
    }
