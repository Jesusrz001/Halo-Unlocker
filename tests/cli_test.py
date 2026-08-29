#!/usr/bin/env python3
"""End-to-end CLI tests. Every test runs the real commands as subprocesses
against a throwaway copy of tests/fixture.sav - never a live save.

    python tests/cli_test.py
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIXTURE = HERE / "fixture.sav"
ENTRY = ROOT / "unlock.py"
PY = sys.executable

sys.path.insert(0, str(ROOT / "src"))

PASSED = 0
FAILED: list[str] = []


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([PY, str(ENTRY), *args], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=120)


def run_script(script: Path) -> subprocess.CompletedProcess:
    return subprocess.run([PY, str(script)], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=300)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASSED
    if condition:
        PASSED += 1
        print(f"  pass  {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL  {name}")
        for line in (detail or "").strip().splitlines()[:6]:
            print(f"          {line}")


class Save:
    def __init__(self, tmp: Path, name: str = "Progress.sav"):
        self.path = tmp / name
        shutil.copy2(FIXTURE, self.path)

    def __call__(self, *args: str) -> subprocess.CompletedProcess:
        return run("--save", str(self.path), *args)

    def counts(self) -> dict[str, tuple[int, int]]:
        groups = json.loads(self("status", "--json").stdout)["groups"]
        return {k: (v["unlocked"], v["total"]) for k, v in groups.items()}


# -------------------------------------------------------------------- layout

def test_layout() -> None:
    roots = [p.name for p in ROOT.glob("*.py")]
    check("unlock.py is the only root .py", roots == ["unlock.py"], str(roots))
    for folder in ("src", "docs", "tests", "tools"):
        check(f"{folder}/ exists", (ROOT / folder).is_dir())
    for mod in ("progress_parser.py", "progress_modifier.py", "registry.py",
                "registry_data.py", "debugmenu.py", "gui.py"):
        check(f"src/{mod} present", (ROOT / "src" / mod).is_file())
    check("progress_modifier has no CLI",
          "argparse" not in (ROOT / "src" / "progress_modifier.py").read_text(),
          "argparse still imported in the library")


def test_no_third_party() -> None:
    import ast
    stdlib = set(sys.stdlib_module_names)
    files = (list(ROOT.glob("*.py")) + list((ROOT / "src").glob("*.py"))
             + list(HERE.glob("*.py")))
    local = {p.stem for p in files}
    third = set()
    for f in files:
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                mods = [a.name.split(".")[0] for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                mods = [n.module.split(".")[0]]
            else:
                continue
            third |= {m for m in mods if m not in stdlib and m not in local}
    check("no third-party imports", not third, f"found: {sorted(third)}")


# ----------------------------------------------------------------- read-only

def test_read_only(s: Save) -> None:
    before = sha(s.path)

    r = run("--help")
    check("--help exits 0", r.returncode == 0, r.stderr)
    for cmd in ("all", "skulls", "enable-skull", "debug-menu", "list-skulls",
                "registry"):
        check(f"--help lists '{cmd}'", cmd in r.stdout, r.stdout)

    r = s("status")
    check("status exits 0", r.returncode == 0, r.stderr)
    check("status shows debug menu", "Debug menu" in r.stdout, r.stdout)

    payload = json.loads(s("status", "--json").stdout)
    check("status --json valid", "groups" in payload)
    check("status --json has debug_menu", "debug_menu" in payload)

    reg = json.loads(s("registry", "--json").stdout)
    check("registry 56 skulls", reg["skulls"]["count"] == 56)
    check("registry 6 hidden skulls", len(reg["skulls"]["hidden_from_ui"]) == 6)
    check("registry all verified",
          all(t["confidence"] == "verified"
              for g in reg["tags"].values() for t in g))
    check("registry lists pruned tag", len(reg["pruned_by_game"]) == 1,
          str(reg["pruned_by_game"]))

    r = s("registry")
    check("registry names new missions",
          "Boarding Action" in r.stdout and "Bitter Harvest" in r.stdout, r.stdout)

    check("list-skulls exits 0", s("list-skulls").returncode == 0)
    check("list-tags exits 0", s("list-tags").returncode == 0)
    dump = s("dump-save")
    check("dump-save exits 0", dump.returncode == 0, dump.stderr)
    check("dump-save shows structure", "GameplayTags" in dump.stdout)

    check("no read command wrote anything", sha(s.path) == before)


def test_dry_run(s: Save) -> None:
    before = sha(s.path)
    for args in (("all", "--dry-run"),
                 ("--dry-run", "all"),
                 ("enable-skull", "iron", "--dry-run"),
                 ("add-tag", "Blam.Skull.Iron", "--dry-run"),
                 ("debug-menu", "on", "--dry-run")):
        r = s(*args)
        check(f"dry-run '{' '.join(args)}' exits 0", r.returncode == 0, r.stderr)
    check("dry-run wrote nothing", sha(s.path) == before)

    r = s("all", "--dry-run", "--json")
    check("dry-run --json lists 203 tags",
          len(json.loads(r.stdout)["would_add"]) == 203, r.stdout)


def test_agent_guard(s: Save) -> None:
    before = sha(s.path)
    for args in (("all",), ("enable-skull", "iron"),
                 ("add-tag", "Blam.Skull.Iron"), ("debug-menu", "on")):
        r = s(*args, "--json")
        check(f"json write guard: {args[0]}", r.returncode == 1, r.stdout + r.stderr)
    check("guarded commands wrote nothing", sha(s.path) == before)


# --------------------------------------------------------------------- writes

def test_unlock_all(s: Save) -> None:
    r = s("all", "--yes")
    check("unlock all exits 0", r.returncode == 0, r.stderr)
    counts = s.counts()
    for group, n in (("skulls", 56), ("missions", 11),
                     ("difficulties", 91), ("rally", 45)):
        check(f"all {group} {n}/{n}", counts[group] == (n, n), str(counts))
    check("write created a backup",
          len(list(s.path.parent.glob(s.path.name + ".bak.*"))) == 1)
    check("re-running all is a no-op", "Nothing to do" in s("all", "--yes").stdout)


def test_restore(s: Save, pristine: str) -> None:
    r = s("restore", "--yes")
    check("restore exits 0", r.returncode == 0, r.stderr)
    check("restore byte-identical to pristine", sha(s.path) == pristine)


def test_groups(tmp: Path) -> None:
    s = Save(tmp, "groups.sav")
    for group, n in (("skulls", 56), ("missions", 11),
                     ("difficulties", 91), ("rally", 45)):
        r = s(group, "--yes")
        check(f"unlock {group} exits 0", r.returncode == 0, r.stderr)
        check(f"{group} now {n}/{n}", s.counts()[group] == (n, n), str(s.counts()))


def test_skulls(tmp: Path) -> None:
    s = Save(tmp, "skulls.sav")
    for i, alias in enumerate(("iron", "IRON", "skull_iron",
                               "Blam.Skull.Iron", "thunder")):
        s2 = Save(tmp, f"alias{i}.sav")
        r = s2("enable-skull", alias, "--yes")
        check(f"alias '{alias}' resolves and writes", r.returncode == 0, r.stderr)

    r = s("enable-skull", "black eye", "--yes")
    check("spaced alias writes", r.returncode == 0, r.stderr)
    check("black eye now present",
          "Blam.Skull.BlackEye" in s("list-tags").stdout)

    r = s("enable-skull", "custom", "--yes")
    check("ambiguous rejected", r.returncode == 1 and "ambiguous" in r.stderr,
          r.stderr)
    r = s("enable-skull", "nope-not-real", "--yes")
    check("unknown rejected",
          r.returncode == 1 and "not a known skull" in r.stderr, r.stderr)

    s("skulls", "--yes")
    check("skulls all on", s.counts()["skulls"] == (56, 56))


def test_removed_commands_are_gone(tmp: Path) -> None:
    """The server merges unlocks upward and never accepts a downgrade, so the
    subtractive commands could not do what their names promised. They are gone;
    remove-tag survives as a documented debugging primitive."""
    s = Save(tmp, "gone.sav")
    for name in ("disable-skull", "lock-skulls", "disable-all"):
        r = s(name, "--yes")
        check(f"{name} no longer exists", r.returncode != 0,
              f"exit {r.returncode}: {r.stdout[:120]}")

    # argparse re-wraps help to the terminal width, so collapse whitespace
    # before matching or these assertions break on a narrow console.
    help_text = " ".join(run("--help").stdout.split())
    check("help does not advertise removed commands",
          not any(n in help_text for n in ("disable-skull", "lock-skulls")),
          help_text)
    check("help warns the tool is one-way",
          "one-way tool" in help_text.lower(), help_text)

    # Maintenance commands are hidden from --help so nobody reaches for them
    # expecting an undo, but they must keep working for existing scripts.
    hidden = ("restore", "list-tags", "dump-save", "add-tag", "remove-tag",
              "dump-json", "apply-json")
    for name in hidden:
        check(f"'{name}' hidden from --help", name not in help_text, help_text)
        r = run(name, "--help")
        check(f"'{name}' still runs", r.returncode == 0, r.stderr)

    check("help points at the dev docs",
          "DEV_COMMANDS.md" in help_text, help_text)
    check("dev docs exist", (ROOT / "docs" / "DEV_COMMANDS.md").is_file())


def test_json_roundtrip(tmp: Path) -> None:
    s = Save(tmp, "json.sav")
    s("all", "--yes")
    full = sha(s.path)
    out = tmp / "dump.json"

    check("dump-json exits 0", s("dump-json", str(out)).returncode == 0)
    check("dump-json wrote a file", out.is_file())

    s("remove-tag", "Blam.Skull.Iron", "--yes")
    check("save changed before apply", sha(s.path) != full)

    r = s("apply-json", str(out), "--yes")
    check("apply-json exits 0", r.returncode == 0, r.stderr)
    check("apply-json restores byte-identical state", sha(s.path) == full)


def test_raw_tags(tmp: Path) -> None:
    s = Save(tmp, "raw.sav")
    tag = "Blam.Skull.Iron"
    check("add-tag exits 0", s("add-tag", tag, "--yes").returncode == 0)
    check("add-tag present", tag in s("list-tags", "--filter", "Iron").stdout)
    check("remove-tag exits 0", s("remove-tag", tag, "--yes").returncode == 0)
    check("remove-tag removed it",
          tag not in s("list-tags", "--filter", "Iron").stdout)


def test_errors(tmp: Path) -> None:
    r = run("--save", str(tmp / "nope.sav"), "status")
    check("missing save exits 1", r.returncode == 1)
    check("missing save explains", "not found" in r.stderr.lower(), r.stderr)

    junk = tmp / "junk.sav"
    junk.write_bytes(b"NOTGVAS" + b"\x00" * 200)
    r = run("--save", str(junk), "status")
    check("non-GVAS exits 1", r.returncode == 1)
    check("non-GVAS names the problem", "GVAS" in r.stderr, r.stderr)

    r = run("--save", str(junk), "status", "--json")
    check("--json errors are json", "error" in json.loads(r.stderr), r.stderr)

    # Regression: corrupt bytes inside a property name used to escape as an
    # uncaught UnicodeDecodeError traceback, bypassing the JSON error contract.
    corrupt = tmp / "corrupt.sav"
    data = bytearray(FIXTURE.read_bytes())
    data[0x740:0x743] = b"\xff\xfe\xfd"
    corrupt.write_bytes(bytes(data))
    r = run("--save", str(corrupt), "status")
    check("corrupt save exits 1", r.returncode == 1, r.stdout + r.stderr)
    check("corrupt save has no traceback",
          "Traceback" not in r.stderr, r.stderr)
    r = run("--save", str(corrupt), "status", "--json")
    check("corrupt save --json stays json",
          "error" in json.loads(r.stderr), r.stderr)

    fresh = Save(tmp, "norestore.sav")
    r = fresh("restore", "--yes")
    check("restore with no backups exits 1", r.returncode == 1, r.stdout + r.stderr)


def test_debug_menu(tmp: Path) -> None:
    import debugmenu
    s = Save(tmp, "dbg.sav")
    ini = tmp / "cfg" / "Game.ini"

    def dbg(*args: str) -> subprocess.CompletedProcess:
        return s("--game-ini", str(ini), *args)

    check("debug-menu status with no ini", "off" in dbg("debug-menu").stdout)
    dbg("debug-menu", "on", "--dry-run")
    check("debug-menu dry-run wrote nothing", not ini.exists())

    r = dbg("debug-menu", "on", "--yes")
    check("debug-menu on exits 0", r.returncode == 0, r.stderr)
    check("all six keys written",
          all(f"{k}=True" in ini.read_text() for k in debugmenu.KEYS))
    check("ini set read-only", not os.access(ini, os.W_OK))
    check("read_state reports on", debugmenu.read_state(ini) == debugmenu.ON)

    ini.chmod(ini.stat().st_mode | stat.S_IWRITE)
    ini.write_text("[/Script/Engine.GameSession]\nMaxPlayers=16\n\n"
                   + ini.read_text())
    r = dbg("debug-menu", "off", "--yes")
    check("debug-menu off exits 0", r.returncode == 0, r.stderr)
    check("debug-menu off reports off", debugmenu.read_state(ini) == debugmenu.OFF)
    check("other ini sections preserved", "MaxPlayers=16" in ini.read_text())

    s2 = Save(tmp, "dbgall.sav")
    ini2 = tmp / "cfg2" / "Game.ini"
    r = s2("--game-ini", str(ini2), "all", "--with-debug-menu", "--yes")
    check("all --with-debug-menu exits 0", r.returncode == 0, r.stderr)
    check("all --with-debug-menu enabled it",
          debugmenu.read_state(ini2) == debugmenu.ON)
    check("all --with-debug-menu still unlocked", s2.counts()["skulls"] == (56, 56))


def test_powershell_scripts(tmp: Path) -> None:
    """The PowerShell scripts had no coverage; that is how backup.ps1 shipped
    writing to tools\\backups\\ after the restructure."""
    backup = ROOT / "tools" / "backup.ps1"
    package = ROOT / "tools" / "package.ps1"

    pwsh = shutil.which("pwsh") or shutil.which("powershell")
    check("a PowerShell host is available", pwsh is not None)
    if not pwsh:
        return

    for script in (backup, package):
        r = subprocess.run(
            [pwsh, "-NoProfile", "-Command",
             f"$e=$null; [void][System.Management.Automation.Language.Parser]::"
             f"ParseFile('{script}', [ref]$null, [ref]$e); "
             f"if ($e) {{ $e | ForEach-Object {{ $_.Message }}; exit 1 }}"],
            capture_output=True, text=True, timeout=120)
        check(f"{script.name} parses", r.returncode == 0, r.stdout + r.stderr)

    # backup.ps1 must resolve its default BackupRoot to the repo root, not to
    # tools\. Assert on the source so the regression cannot silently return.
    src = backup.read_text(encoding="utf-8")
    check("backup.ps1 default BackupRoot escapes tools\\",
          "Split-Path $PSScriptRoot -Parent" in src,
          "default no longer resolves to the repo root")

    # Exercise it end to end against throwaway saves.
    saves = tmp / "fakesaves"
    saves.mkdir()
    (saves / "Progress.sav").write_bytes(FIXTURE.read_bytes())
    (saves / "CoreSave_0.sav").write_bytes(b"HALO" + b"\x00" * 64)
    out = tmp / "bk"

    r = subprocess.run(
        [pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(backup),
         "-Label", "unittest", "-SaveDir", str(saves), "-BackupRoot", str(out)],
        capture_output=True, text=True, timeout=180)
    check("backup.ps1 runs", r.returncode == 0, r.stdout + r.stderr)

    made = list(out.glob("*-unittest"))
    check("backup.ps1 created one labelled folder", len(made) == 1, str(made))
    if made:
        for name in ("Progress.sav", "CoreSave_0.sav", "checksums.txt"):
            check(f"backup contains {name}", (made[0] / name).is_file())
        check("backup copy is byte-identical",
              (made[0] / "Progress.sav").read_bytes() == FIXTURE.read_bytes())
        check("checksums.txt records a sha256",
              len(re.findall(r"\b[A-F0-9]{64}\b",
                             (made[0] / "checksums.txt").read_text())) == 2)

    # PyInstaller must stay pinned - it is compiled into the shipped exe.
    pkg = package.read_text(encoding="utf-8")
    check("PyInstaller version is pinned",
          re.search(r"pyinstaller==\d+\.\d+", pkg) is not None,
          "unpinned pip install would pull today's release into the .exe")


def test_suites() -> None:
    for name in ("roundtrip_test.py", "registry_test.py"):
        r = run_script(HERE / name)
        check(f"{name} passes", r.returncode == 0, r.stdout + r.stderr)


def main() -> int:
    if not FIXTURE.is_file():
        print(f"missing fixture: {FIXTURE}", file=sys.stderr)
        return 2

    print(f"root:    {ROOT}")
    print(f"fixture: {FIXTURE.name} ({FIXTURE.stat().st_size} bytes)")
    print(f"python:  {sys.version.split()[0]}\n")

    print("layout")
    test_layout()
    print("\ndependencies")
    test_no_third_party()

    with tempfile.TemporaryDirectory(prefix="metsave-cli-") as td:
        tmp = Path(td)
        pristine = sha(FIXTURE)
        s = Save(tmp)

        print("\nread-only commands")
        test_read_only(s)
        print("\ndry run")
        test_dry_run(s)
        print("\nagent guard")
        test_agent_guard(s)
        print("\nunlock all")
        test_unlock_all(s)
        print("\nrestore")
        test_restore(s, pristine)
        print("\nindividual groups")
        test_groups(tmp)
        print("\nskull commands")
        test_skulls(tmp)
        print("\nremoved subtractive commands")
        test_removed_commands_are_gone(tmp)
        print("\njson dump/apply")
        test_json_roundtrip(tmp)
        print("\nraw tag commands")
        test_raw_tags(tmp)
        print("\nerror handling")
        test_errors(tmp)
        print("\npowershell scripts")
        test_powershell_scripts(tmp)
        print("\ndebug menu")
        test_debug_menu(tmp)

    print("\nother suites")
    test_suites()

    total = PASSED + len(FAILED)
    print()
    print(f"{PASSED}/{total} checks passed")
    if FAILED:
        print("\nfailed:")
        for name in FAILED:
            print(f"  {name}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
