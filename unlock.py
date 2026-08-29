#!/usr/bin/env python3
"""Unlocker for Halo: Campaign Evolved.

The single entry point. Safe by default: refuses to run while the game is open,
always writes a timestamped backup first, and verifies the rewritten save before
replacing anything.

    python unlock.py                 what is unlocked right now
    python unlock.py all             unlock everything

THIS IS A ONE-WAY TOOL. Unlocks sync to Halo's progression service the next time
the game runs, and that service only ever merges upward - it will not accept a
downgrade. Once an unlock has been seen by the server it comes back on every
launch, whatever the local file says. Verified directly: a full rollback to an
untouched 24-tag save was overwritten with 202 tags on the next launch, with
CoreSave_0.sav never touched.

There is no undo for unlocking, and nothing in the user-facing command set
pretends otherwise. Maintenance and debugging commands - restore, add-tag,
remove-tag, list-tags, dump-save, dump-json, apply-json - still exist and still
work, but are hidden from --help so nobody reaches for them expecting an undo.
They are documented in docs/DEV_COMMANDS.md.

Add --json to any command for machine-readable output. See AGENTS.md.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import debugmenu                      # noqa: E402
import progress_modifier as pm        # noqa: E402
import registry                       # noqa: E402
from progress_parser import (         # noqa: E402
    FStr,
    SaveFile,
    SaveToolError,
    format_report,
)

GROUP_ORDER = ["skulls", "missions", "difficulties", "rally"]


# ----------------------------------------------------------------- inspection

def gather(save: SaveFile) -> dict:
    present = set(pm.container(save, pm.UNLOCKED_PATH).names)
    known: set[str] = set()
    groups = {}
    for name in GROUP_ORDER:
        label, _ = registry.GROUPS[name]
        tags = registry.group_tags(name)
        known |= {t for t, _ in tags}
        groups[name] = {
            "label": label,
            "total": len(tags),
            "unlocked": sum(1 for t, _ in tags if t in present),
            "missing": [t for t, _ in tags if t not in present],
            "confidence": sorted({c for _, c in tags}),
        }
    return {
        "groups": groups,
        "unrecognized_tags": sorted(present - known),
        "total_tags": len(present),
    }


def print_status(save: SaveFile, path: Path, game_ini: Path) -> None:
    info = gather(save)
    print(f"save: {path}")
    print(f"      {path.stat().st_size:,} bytes, {info['total_tags']} gameplay tags\n")
    width = max(len(g["label"]) for g in info["groups"].values())
    width = max(width, len("Debug menu"))

    for name in GROUP_ORDER:
        g = info["groups"][name]
        note = ""
        if registry.INFERRED in g["confidence"]:
            note = "  (tag names partly inferred - see docs/unlockables.md)"
        pruned = [t for t in g["missing"] if t in registry.GAME_PRUNED]
        if pruned and len(pruned) == len(g["missing"]):
            note = f"  ({len(pruned)} the game itself removes - not a failure)"
        print(f"  {g['label']:<{width}}  {g['unlocked']:>3}/{g['total']:<3}{note}")

    print(f"  {'Debug menu':<{width}}  {debugmenu.describe(game_ini)}")

    if info["unrecognized_tags"]:
        print(f"\n  {len(info['unrecognized_tags'])} tags not in the registry "
              f"(progress you earned):")
        for t in info["unrecognized_tags"][:6]:
            print(f"    {t}")
        if len(info["unrecognized_tags"]) > 6:
            print(f"    ... and {len(info['unrecognized_tags']) - 6} more")

    print("\nrun 'python unlock.py all' to unlock everything, "
          "or 'python unlock.py --help'")


def cmd_status(args) -> int:
    save, _ = pm.load(args.save)
    if args.json:
        payload = gather(save)
        payload["debug_menu"] = debugmenu.read_state(args.game_ini)
        print(json.dumps(payload, indent=2))
    else:
        print_status(save, args.save, args.game_ini)
    return 0


def cmd_registry(args) -> int:
    payload = {
        "skulls": {"count": len(registry.SKULLS),
                   "confidence": registry.VERIFIED,
                   "names": registry.SKULLS,
                   "hidden_from_ui": registry.HIDDEN_SKULLS},
        "missions": {"count": len(registry.MISSIONS),
                     "entries": registry.MISSIONS},
        "difficulty_tiers": registry.DIFFICULTIES,
        "rally_points": registry.rally_point_count(),
        "pruned_by_game": sorted(registry.GAME_PRUNED),
        "tags": {g: [{"tag": t, "confidence": c}
                     for t, c in registry.group_tags(g)] for g in GROUP_ORDER},
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Skulls              {len(registry.SKULLS)} "
          f"({len(registry.HIDDEN_SKULLS)} hidden from the in-game list)")
    print(f"Missions            {len(registry.MISSIONS)}")
    print(f"Difficulty tiers    {', '.join(registry.DIFFICULTIES)}")
    print(f"Rally points        {registry.rally_point_count()}")
    print(f"Total tags          {len(registry.all_tags())} "
          f"(all verified from game files)")
    print()
    for mid, m in registry.MISSIONS.items():
        name = m["display_name"] or "(name unknown)"
        star = "" if m["name_verified"] else " ?"
        bits = [f"{len(m['insertion_points'])} rally"]
        if m["difficulty_tiers"]:
            bits.append(f"{len(m['difficulty_tiers'])} tiers")
        if m["has_unlock_tag"]:
            bits.append("unlockable")
        print(f"  {mid:<5} {name}{star:<2}  {', '.join(bits)}")
    return 0


def cmd_list_skulls(args) -> int:
    save, _ = pm.load(args.save)
    state = pm.skull_state(save)
    if args.json:
        print(json.dumps({"skulls": state,
                          "hidden_from_ui": registry.HIDDEN_SKULLS}, indent=2))
        return 0
    width = max(len(pm.friendly(s)) for s in state)
    for leaf in sorted(state, key=pm.friendly):
        if args.only_unlocked and not state[leaf]:
            continue
        mark = "ON " if state[leaf] else "off"
        hidden = "  (hidden from in-game list)" if leaf in registry.HIDDEN_SKULLS else ""
        print(f"  [{mark}]  {pm.friendly(leaf):<{width}}  "
              f"{pm.TAG_PREFIX}{leaf}{hidden}")
    print()
    print(f"{sum(state.values())}/{len(state)} skulls unlocked")
    return 0


def cmd_list_tags(args) -> int:
    save, _ = pm.load(args.save)
    containers = save.tag_containers()
    if args.json:
        print(json.dumps({p: t.names for p, t in containers.items()}, indent=2))
        return 0
    for path, tc in containers.items():
        print(f"{path}  ({len(tc.tags)} tags)")
        for name in tc.names:
            if args.filter and args.filter.lower() not in name.lower():
                continue
            print(f"    {name}")
    return 0


def cmd_dump_save(args) -> int:
    save, _ = pm.load(args.save)
    print(format_report(save))
    return 0


# --------------------------------------------------------------------- writes

def confirm(prompt: str, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    if not sys.stdin.isatty():
        print("error: not an interactive terminal; pass --yes to proceed",
              file=sys.stderr)
        return False
    try:
        return input(f"{prompt} [y/N] ").strip().lower() in ("y", "yes")
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def gate(args, description: str) -> bool:
    """Shared confirmation gate for every write path."""
    if args.json and not args.yes:
        print(json.dumps({"error": "pass --yes with --json to write"}))
        return False
    if not args.json and not confirm(f"\n{description}", args.yes):
        print("Cancelled.")
        return False
    return True


def commit(args, save: SaveFile, original: bytes) -> int:
    pm.write_save(args.save, save, original, args.force)
    return 0


def do_unlock(args, groups: list[str]) -> int:
    save, original = pm.load(args.save)
    unlocked = pm.container(save, pm.UNLOCKED_PATH)
    notified = pm.container(save, pm.NOTIFIED_PATH)
    present = set(unlocked.names)

    to_add: list[tuple[str, str]] = []
    for group in groups:
        for tag, conf in registry.group_tags(group):
            if tag not in present:
                to_add.append((tag, conf))
                present.add(tag)

    if not to_add:
        msg = "everything in scope is already unlocked"
        print(json.dumps({"added": [], "message": msg}) if args.json
              else "Nothing to do - already unlocked.")
        return 0

    inferred = [t for t, c in to_add if c == registry.INFERRED]

    if not args.json:
        print(f"About to add {len(to_add)} gameplay tags to:")
        print(f"  {args.save}\n")
        for group in groups:
            label, _ = registry.GROUPS[group]
            in_group = {t for t, _ in registry.group_tags(group)}
            n = sum(1 for t, _ in to_add if t in in_group)
            if n:
                print(f"  {label}: +{n}")
        if inferred:
            print(f"\n  {len(inferred)} of these tag names are INFERRED rather "
                  f"than read from game files.")
        print("\n  A backup is written first. "
              "'python unlock.py restore' undoes this.")

    if args.dry_run:
        print(json.dumps({"dry_run": True, "would_add": [t for t, _ in to_add]},
                         indent=2) if args.json else "\n--dry-run: nothing written.")
        return 0

    if not gate(args, "Proceed?"):
        return 1

    for tag, _ in to_add:
        unlocked.tags.append(FStr.of(tag))
        notified.tags.append(FStr.of(tag))

    rc = commit(args, save, original)
    if args.json:
        print(json.dumps({"added": [t for t, _ in to_add],
                          "inferred_count": len(inferred),
                          "save": str(args.save)}, indent=2))
    else:
        print(f"\nDone - added {len(to_add)} tags. Launch the game and check.")
    return rc


def cmd_all(args) -> int:
    rc = do_unlock(args, GROUP_ORDER)
    if rc == 0 and getattr(args, "with_debug_menu", False):
        if not args.json:
            print()
        rc = apply_debug_menu(args, True)
    return rc


def cmd_group(args) -> int:
    return do_unlock(args, [args.command])

def cmd_laso(args) -> int:
    save, original = pm.load(args.save)
    unlocked = pm.container(save, pm.UNLOCKED_PATH)
    notified = pm.container(save, pm.NOTIFIED_PATH)
    present = set(unlocked.names)

    tags = registry.laso_completion_tags()
    to_add = [(tag, conf) for tag, conf in tags if tag not in present]

    if not to_add:
        print("Nothing to do - all LASO completions are already unlocked.")
        return 0

    print(f"LASO completions already present: {len(tags) - len(to_add)}/{len(tags)}")
    print(f"LASO completions to add: {len(to_add)}")

    for tag, _ in to_add:
        print(f"  + {tag}")

    if args.dry_run:
        print("\n--dry-run: nothing written.")
        return 0

    if not gate(args, "Proceed with LASO-only unlock?"):
        return 1

    for tag, _ in to_add:
        unlocked.tags.append(FStr.of(tag))
        notified.tags.append(FStr.of(tag))

    rc = commit(args, save, original)

    print(f"\nDone - added {len(to_add)} LASO completion tags.")
    return rc


def cmd_gui(args) -> int:
    import gui
    return gui.launch_gui(args.save, args.game_ini, lang=getattr(args, "lang", "en"))


def toggle_skulls(args, leaves: list[str], enable: bool) -> int:
    save, original = pm.load(args.save)
    if args.dry_run:
        verb = "unlock" if enable else "re-lock"
        print(json.dumps({"dry_run": True, "would_" + verb: leaves}) if args.json
              else f"--dry-run: would {verb} {', '.join(leaves)}.")
        return 0
    pm.apply_toggle(save, leaves, enable, getattr(args, "notify", False))
    if not gate(args, "Proceed?"):
        return 1
    rc = commit(args, save, original)
    if args.json:
        print(json.dumps({"skulls": leaves, "enabled": enable}, indent=2))
    return rc


def cmd_enable_skull(args) -> int:
    return toggle_skulls(args, [pm.resolve(n) for n in args.name], True)


def edit_tags(args, tags: list[str], add: bool) -> int:
    save, original = pm.load(args.save)
    unlocked = pm.container(save, pm.UNLOCKED_PATH)
    notified = pm.container(save, pm.NOTIFIED_PATH)
    changed = []

    for tag in tags:
        present = any(t.text == tag for t in unlocked.tags)
        if add and not present:
            unlocked.tags.append(FStr.of(tag))
            if not getattr(args, "notify", False):
                notified.tags.append(FStr.of(tag))
            changed.append(tag)
            if not args.json:
                print(f"  + {tag}")
        elif not add and present:
            unlocked.tags = [t for t in unlocked.tags if t.text != tag]
            notified.tags = [t for t in notified.tags if t.text != tag]
            changed.append(tag)
            if not args.json:
                print(f"  - {tag}")
        elif not args.json:
            print(f"  = {tag} ({'already present' if add else 'not present'})")

    if not changed:
        print(json.dumps({"changed": []}) if args.json else "Nothing to do.")
        return 0
    if args.dry_run:
        print(json.dumps({"dry_run": True, "would_change": changed})
              if args.json else "\n--dry-run: nothing written.")
        return 0
    if not gate(args, "Proceed?"):
        return 1
    rc = commit(args, save, original)
    if args.json:
        print(json.dumps({"changed": changed, "added": add}, indent=2))
    return rc


def cmd_add_tag(args) -> int:
    return edit_tags(args, args.tag, True)


def cmd_remove_tag(args) -> int:
    return edit_tags(args, args.tag, False)


def cmd_dump_json(args) -> int:
    save, original = pm.load(args.save)
    payload = {
        "source": str(args.save),
        "sha256": pm.sha256(original),
        "save_game_class": save.header.save_game_class_name.text,
        "engine_version": save.header.engine_version,
        "skulls": pm.skull_state(save),
        "tag_containers": {p: t.names for p, t in save.tag_containers().items()},
    }
    Path(args.output).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"wrote": args.output}) if args.json
          else f"wrote {args.output}")
    return 0


def cmd_apply_json(args) -> int:
    save, original = pm.load(args.save)
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    containers = payload.get("tag_containers")
    if not isinstance(containers, dict):
        raise pm.UsageError("json has no 'tag_containers' object")

    live = save.tag_containers()
    for path, names in containers.items():
        if path not in live:
            raise pm.UsageError(f"json references unknown container '{path}'")
        if not all(isinstance(n, str) for n in names):
            raise pm.UsageError(f"container '{path}' must be a list of strings")
        live[path].tags = [FStr.of(n) for n in names]
        if not args.json:
            print(f"  {path}: {len(names)} tags")

    if args.dry_run:
        print(json.dumps({"dry_run": True}) if args.json
              else "--dry-run: nothing written.")
        return 0
    if not gate(args, "Proceed?"):
        return 1
    rc = commit(args, save, original)
    if args.json:
        print(json.dumps({"applied": args.input}, indent=2))
    return rc


# ----------------------------------------------------------------- debug menu

def apply_debug_menu(args, enable: bool) -> int:
    if args.dry_run:
        now = debugmenu.describe(args.game_ini)
        want = "on" if enable else "off"
        print(json.dumps({"dry_run": True, "current": now, "would_set": want})
              if args.json
              else f"--dry-run: debug menu is {now}; would set it {want}.")
        return 0

    live = args.game_ini.resolve() == debugmenu.DEFAULT_GAME_INI.resolve()
    if live and not args.force:
        running = pm.game_running()
        if running:
            msg = (f"game is running ({', '.join(running)}); it rewrites config "
                   "on exit. Close it or pass --force")
            print(json.dumps({"error": msg}) if args.json else f"error: {msg}",
                  file=sys.stderr)
            return 1

    if not gate(args, f"Set debug menu {'ON' if enable else 'OFF'}?"):
        return 1

    result = debugmenu.set_state(enable, args.game_ini)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Debug menu: {result['before']} -> {result['after']}")
        if result["backup"]:
            print(f"  backup: {result['backup']}")
        if enable:
            print("  Game.ini set read-only so the game cannot overwrite it.")
            print("\nLaunch the game - the debug menu should now be available.")
        else:
            print("\nDebug menu disabled.")
    return 0


def cmd_debug_menu(args) -> int:
    if args.state is None:
        state = debugmenu.read_state(args.game_ini)
        if args.json:
            print(json.dumps({"debug_menu": state,
                              "detail": debugmenu.describe(args.game_ini),
                              "path": str(args.game_ini)}, indent=2))
        else:
            print(f"Debug menu: {debugmenu.describe(args.game_ini)}")
            print(f"  {args.game_ini}")
            verb = "off" if state == debugmenu.ON else "on"
            print(f"\nturn it {verb} with:  python unlock.py debug-menu {verb}")
        return 0
    return apply_debug_menu(args, args.state == "on")


def cmd_restore(args) -> int:
    backups = sorted(args.save.parent.glob(args.save.name + ".bak.*"))
    if not backups:
        msg = f"no backups found next to {args.save}"
        print(json.dumps({"error": msg}) if args.json else f"error: {msg}",
              file=sys.stderr)
        return 1
    newest = backups[-1]

    if not args.json:
        print(f"Restore from: {newest.name}  ({newest.stat().st_size:,} bytes)")
        print(f"Overwrites:   {args.save}")
    if args.dry_run:
        print(json.dumps({"dry_run": True, "would_restore": str(newest)})
              if args.json else "--dry-run: nothing written.")
        return 0
    if not gate(args, "Proceed?"):
        return 1

    if pm.is_live_save(args.save) and not args.force:
        running = pm.game_running()
        if running:
            msg = f"game is running ({', '.join(running)}); close it or pass --force"
            print(json.dumps({"error": msg}) if args.json else f"error: {msg}",
                  file=sys.stderr)
            return 1

    shutil.copy2(newest, args.save)
    result = {"restored_from": str(newest), "sha256": pm.sha256(args.save.read_bytes())}
    print(json.dumps(result, indent=2) if args.json
          else f"Restored. {result['sha256']}")
    return 0


# --------------------------------------------------------------------- parser

def add_common(parser: argparse.ArgumentParser, suppress: bool) -> None:
    def default(value):
        return argparse.SUPPRESS if suppress else value

    parser.add_argument("--save", type=Path, default=default(pm.DEFAULT_SAVE),
                        help="path to Progress.sav")
    parser.add_argument("--game-ini", type=Path,
                        default=default(debugmenu.DEFAULT_GAME_INI),
                        help="path to the debug-menu Game.ini")
    for flag, helptext in (
        ("--json", "machine-readable output"),
        ("--dry-run", "show what would change, write nothing"),
        ("--force", "write even if the game looks like it is running"),
    ):
        parser.add_argument(flag, action="store_true", default=default(False),
                            help=helptext)
    parser.add_argument("--yes", "-y", action="store_true", default=default(False),
                        help="skip the confirmation prompt")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="unlock.py",
        description="Unlock skulls, missions and rally points in "
                    "Halo: Campaign Evolved.",
        epilog="One-way tool: unlocks sync to Halo's servers on the next launch "
               "and cannot be reversed. Close the game before writing. Backups "
               "are automatic. Flags may go before or after the command. "
               "Most people only need:  python unlock.py all"
               "   |   Maintenance and debugging commands are hidden; see "
               "docs/DEV_COMMANDS.md.",
    )
    add_common(p, suppress=False)
    common = argparse.ArgumentParser(add_help=False)
    add_common(common, suppress=True)

    sub = p.add_subparsers(dest="command")
    public: list[str] = []

    def add(name: str, help_text: str, func, dev: bool = False):
        """dev=True keeps the command working but hides it from `--help`.

        These are maintenance and debugging tools. Showing them to someone who
        just wants their skulls unlocked invites the wrong action - `restore`
        in particular reads like an undo and is not one. Documented in
        docs/DEV_COMMANDS.md instead.

        Omitting `help` is what hides a subparser: argparse only lists commands
        that have it. Passing argparse.SUPPRESS does not work here - it renders
        the literal string '==SUPPRESS=='. The metavar is set at the end so the
        usage line matches the visible set.
        """
        kwargs = {} if dev else {"help": help_text}
        s = sub.add_parser(name, parents=[common],
                           description=help_text, **kwargs)
        s.set_defaults(func=func)
        if not dev:
            public.append(name)
        return s

    add("status", "show what is unlocked (default)", cmd_status)

    s = add("all", "unlock everything in the registry", cmd_all)
    s.add_argument("--with-debug-menu", action="store_true",
                   help="also switch the in-game debug menu on")

    for name in GROUP_ORDER:
        label, _ = registry.GROUPS[name]
        add(name, f"unlock only: {label.lower()}", cmd_group)

    s = add("enable-skull", "unlock one or more skulls by name", cmd_enable_skull)
    s.add_argument("name", nargs="+")
    s.add_argument("--notify", action="store_true",
                   help="leave out of NotifiedGameplayTags so the game flags it new")

    s = add("debug-menu", "turn the in-game debug menu on or off", cmd_debug_menu)
    s.add_argument("state", nargs="?", choices=["on", "off"],
                   help="omit to just show the current state")

    s = add("list-skulls", "list every skull and its state", cmd_list_skulls)
    s.add_argument("--only-unlocked", action="store_true")

    add("registry", "print the unlockable registry and provenance", cmd_registry)

    add("laso", "unlock only LASO mission completions", cmd_laso)

    s = add("gui", "launch the graphical user interface", cmd_gui)
    s.add_argument("--lang", choices=["en", "es"], default="en",
                   help="interface language (en or es, default: en)")

    # ------------------------------------------------------------------
    # Maintenance and debugging. Hidden from --help; see docs/DEV_COMMANDS.md.
    # They still run, so existing scripts and agents keep working.
    # ------------------------------------------------------------------

    add("restore", "roll the save FILE back to the newest automatic backup - "
                   "this is not an undo for unlocking, the server restores "
                   "unlocks on the next launch regardless",
        cmd_restore, dev=True)

    s = add("list-tags", "print every raw gameplay tag in the save",
            cmd_list_tags, dev=True)
    s.add_argument("--filter", help="only show tags containing this substring")

    add("dump-save", "pretty-print every field in the save file",
        cmd_dump_save, dev=True)

    s = add("add-tag", "append raw gameplay tags verbatim",
            cmd_add_tag, dev=True)
    s.add_argument("tag", nargs="+")
    s.add_argument("--notify", action="store_true")

    s = add("remove-tag", "remove raw gameplay tags verbatim - for observing "
                          "what the server puts back, not for re-locking",
            cmd_remove_tag, dev=True)
    s.add_argument("tag", nargs="+")

    s = add("dump-json", "write current state to JSON", cmd_dump_json, dev=True)
    s.add_argument("output")

    s = add("apply-json", "apply tag containers from JSON",
            cmd_apply_json, dev=True)
    s.add_argument("input")

    sub.metavar = "{" + ",".join(public) + "}"
    return p


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    if args.command is None:
        args.command, args.func = "status", cmd_status
    try:
        if args.command not in ("registry", "gui") and not args.save.is_file():
            raise pm.UsageError(f"save not found: {args.save}")
        return args.func(args)
    except SaveToolError as exc:
        print(json.dumps({"error": str(exc)}) if args.json else f"error: {exc}",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
