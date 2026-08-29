#Requires -Version 5.1
<#
.SYNOPSIS
  Builds a self-contained distributable of the unlocker.

.DESCRIPTION
  -Target user  minimal: what a player needs to unlock things.
  -Target dev   everything except game-derived files: adds AGENTS.md, tests,
                research docs and tools.
  -Target exe   standalone .exe via PyInstaller. No Python needed to run.
                Ships Unlock.exe + double-clickable .bat wrappers + plain
                README.txt. Warns about SmartScreen up front.
  -Target all   builds user, dev, and exe in sequence. Tests run once up
                front, not three times.

  Never included, in any target:
    backups\, snapshots\, *.sav  - real save files (personal progress)
    extract\                     - third-party binary + assets from the game
    __pycache__, dist\

  All targets: run tests first (refuse on fail), refuse any leaked personal
  or game-derived files in staging, and verify from a clean temp extraction.

  Output is pure Python (user/dev) or a standalone .exe (exe), and runs from
  any folder.
#>
[CmdletBinding()]
param(
    [ValidateSet('user', 'dev', 'exe', 'all')][string]$Target = 'user',
    [string]$Name,
    [switch]$SkipTests,
    [string]$PythonExe = 'python',
    # Pinned: the only third-party dependency anywhere in this project, and it
    # is compiled into the shipped .exe. Bump deliberately.
    [string]$PyInstallerVersion = 'pyinstaller==6.11.1'
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

# ------------------------------------------- meta target: build all three

if ($Target -eq 'all') {
    if ($Name) { throw "-Name cannot be combined with -Target all" }

    if (-not $SkipTests) {
        Write-Host "Running tests once for all targets..." -ForegroundColor Cyan
        Push-Location $root
        try {
            $testOut = & $PythonExe tests\cli_test.py 2>&1
            if ($LASTEXITCODE -ne 0) {
                $testOut | Select-Object -Last 12
                throw "tests failed - refusing to package"
            }
            Write-Host "  $($testOut | Select-Object -Last 1)" -ForegroundColor Green
        } finally { Pop-Location }
        Write-Host ""
    }

    foreach ($t in 'user', 'dev', 'exe') {
        Write-Host "===== $t =====" -ForegroundColor Magenta
        & $PSCommandPath -Target $t -SkipTests -PythonExe $PythonExe
        Write-Host ""
    }

    Write-Host "All three targets built. Zips:" -ForegroundColor Green
    Get-ChildItem (Join-Path $root 'dist') -Filter 'halo-unlocker-*.zip' |
        Sort-Object Name |
        ForEach-Object {
            $kb = [math]::Round($_.Length / 1KB, 1)
            Write-Host ("  {0,-40} {1,10:N1} KB" -f $_.Name, $kb)
        }
    return
}

if (-not $Name) { $Name = "halo-unlocker-$Target" }

$dist = Join-Path $root 'dist'
$stage = Join-Path $dist $Name
if (-not (Test-Path $dist)) { New-Item -ItemType Directory -Path $dist -Force | Out-Null }

# ---------------------------------------------------------------- 1. tests

if (-not $SkipTests) {
    Write-Host "Running tests before packaging..." -ForegroundColor Cyan
    Push-Location $root
    try {
        # Capture rather than pipe: Select-Object -First stops the upstream
        # command early and leaves $LASTEXITCODE non-zero on a healthy run.
        $testOut = & $PythonExe tests\cli_test.py 2>&1
        if ($LASTEXITCODE -ne 0) {
            $testOut | Select-Object -Last 12
            throw "tests failed - refusing to package"
        }
        Write-Host "  $($testOut | Select-Object -Last 1)" -ForegroundColor Green
    } finally { Pop-Location }
    Write-Host ""
}

# --------------------------------------------------------------- 2. stage

if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Path $stage -Force | Out-Null

if ($Target -eq 'exe') {
    Write-Host "Building standalone Unlock.exe with PyInstaller..." -ForegroundColor Cyan

    $venv = Join-Path $dist ".buildvenv"
    $venvPy = Join-Path $venv "Scripts\python.exe"
    if (-not (Test-Path $venvPy)) {
        Write-Host "  creating build venv at $venv" -ForegroundColor DarkGray
        & $PythonExe -m venv $venv
        if ($LASTEXITCODE -ne 0) { throw "failed to create build venv (is Python 3 installed?)" }
    }

    # Pinned deliberately. This is the project's only third-party code and the
    # only supply-chain surface: an unpinned install would pull whatever
    # PyInstaller published today straight into the shipped .exe. Bump this
    # consciously, not implicitly.
    Write-Host "  ensuring $PyInstallerVersion is installed" -ForegroundColor DarkGray
    & $venvPy -m pip install --quiet --disable-pip-version-check $PyInstallerVersion
    if ($LASTEXITCODE -ne 0) { throw "pip install $PyInstallerVersion failed" }

    $workDir = Join-Path $dist ".pybuild"
    if (Test-Path $workDir) { Remove-Item $workDir -Recurse -Force }
    New-Item -ItemType Directory -Path $workDir -Force | Out-Null

    Write-Host "  running PyInstaller (this takes ~20s cold, ~5s cached)" -ForegroundColor DarkGray
    $piArgs = @(
        '--onefile',
        '--console',
        '--name', 'Unlock',
        '--distpath', $stage,
        '--workpath', $workDir,
        '--specpath', $workDir,
        '--paths', (Join-Path $root 'src'),
        '--noconfirm',
        (Join-Path $root 'unlock.py')
    )
    $piOut = & $venvPy -m PyInstaller @piArgs 2>&1
    if ($LASTEXITCODE -ne 0) {
        $piOut | Select-Object -Last 20
        throw "PyInstaller build failed"
    }
    Remove-Item $workDir -Recurse -Force

    # Double-click wrappers. Each cd's to the exe folder so it works no matter
    # where the user drops the folder. Each pauses at end so the window stays.
    $bats = @{
        'Launch GUI.bat' = @"
@echo off
setlocal
cd /d "%~dp0"
start "" "%~dp0Unlock.exe" gui
"@
        'Unlock Everything.bat' = @"
@echo off
setlocal
cd /d "%~dp0"
echo.
echo === Halo: Campaign Evolved Unlocker ===
echo.
echo This unlocks every skull, mission, difficulty and rally point.
echo.
echo THIS CANNOT BE UNDONE. Unlocks sync to Halo's servers the next
echo time the game runs and come back on every launch afterwards.
echo Restoring a backup does not reverse it. Be sure.
echo.
echo Close the game first if it's running.
echo.
echo Press Ctrl+C to cancel, or
pause
echo.
"%~dp0Unlock.exe" all --yes
echo.
pause
"@
        'Show Status.bat' = @"
@echo off
setlocal
cd /d "%~dp0"
"%~dp0Unlock.exe" status
echo.
pause
"@
        'Enable Debug Menu.bat' = @"
@echo off
setlocal
cd /d "%~dp0"
echo.
echo === Halo: Campaign Evolved Unlocker - Debug Menu ===
echo Turns on the hidden in-game debug menu (skulls, teleport, free cam).
echo Press G on the main menu after launching.
echo.
pause
echo.
"%~dp0Unlock.exe" debug-menu on --yes
echo.
pause
"@
    }
    foreach ($n in $bats.Keys) {
        Set-Content -Path (Join-Path $stage $n) -Value $bats[$n] -Encoding ASCII
    }

    # Purpose-built README for the exe audience. The repo README assumes Python
    # and would confuse someone who just downloaded the exe.
    $readme = @"
Halo: Campaign Evolved - Unlocker
==================================

Unlocks every skull, mission, difficulty tier, and rally point by
editing your save file. No Python needed. No game files touched.
Reversible.


How to use
----------

1. Close the game.
2. Double-click "Unlock Everything.bat".
3. Launch the game.

That's it.


THERE IS NO UNDO - read before step 2
-------------------------------------

Unlocks sync to Halo's servers the next time the game runs, and
that service only ever merges upward - it will not accept a
downgrade. Once an unlock has reached the server it comes back
on every launch, whatever the local save file says.

This was tested directly: the save was rolled all the way back
to an untouched backup, the debug menu was switched off, and the
game was launched. Everything came back unlocked.

Nothing undoes it. Be sure before you run it.


The files
---------

  Unlock Everything.bat       Unlock everything. Permanent.
  Show Status.bat             See what is currently unlocked.
  Enable Debug Menu.bat       Turn on the hidden in-game debug menu.
  Unlock.exe                  The tool itself (full CLI available).


Is this safe?
-------------

Yes. Every write:
  - refuses to run while the game is open
  - backs up your save first (to backups/)
  - re-parses its own output to prove it round-trips exactly
  - prints old and new file hashes so you can see what changed

Your campaign progress (checkpoints, saves) is never touched.

A backup of your save is written next to it before every change,
named Progress.sav.bak.<timestamp>, in:

  %LOCALAPPDATA%\Meteorite\Saved\SaveGames\

If a write ever goes wrong you can copy one back by hand. Note
that this recovers the file, not your unlock state - unlocks come
back from the server regardless.


Windows may warn about the .exe
-------------------------------

It's an unsigned executable, so SmartScreen may say "Windows
protected your PC". Click "More info" -> "Run anyway".

Nothing in this tool phones home or touches anything outside
your save folder.


Command line
------------

Unlock.exe is a full CLI. Open a terminal here and run:

  Unlock.exe --help
  Unlock.exe status
  Unlock.exe skulls --yes
  Unlock.exe debug-menu on --yes

--json and --dry-run flags available for scripting.


Disclaimer
----------

Unofficial fan tool. Not affiliated with or endorsed by 343
Industries, Xbox Game Studios, or Microsoft. Halo and Halo:
Campaign Evolved are their trademarks.

This edits your own local single-player save. The game has no
multiplayer and no anti-cheat, so there is nobody to cheat
against. Two honest caveats anyway:

  - Unlocking things you haven't earned can spoil content, and
    may fire Steam achievements you'd rather earn yourself.
  - It cannot be undone. Unlocks reach Halo's servers on the
    next launch and merge into your account permanently.
  - Save editing is at your own risk. This backs up before every
    write, but your saves are your responsibility. No warranty.

Nothing here modifies, patches, or redistributes game files.
"@
    Set-Content -Path (Join-Path $stage 'README.txt') -Value $readme -Encoding UTF8

} else {
    # -------- user / dev: manifest-driven copy --------
    $manifest = [ordered]@{
        'unlock.py'                = @('user', 'dev')
        'Launch GUI.bat'           = @('user', 'dev')
        'README.md'                = @('user', 'dev')
        'src\progress_parser.py'   = @('user', 'dev')
        'src\progress_modifier.py' = @('user', 'dev')
        'src\registry.py'          = @('user', 'dev')
        'src\registry_data.py'     = @('user', 'dev')
        'src\debugmenu.py'         = @('user', 'dev')
        'src\gui.py'               = @('user', 'dev')
        'docs\GUIDE.md'            = @('user', 'dev')
        'docs\guide.html'          = @('user', 'dev')
        'AGENTS.md'                = @('dev')
        'docs\DEV_COMMANDS.md'     = @('dev')
        'docs\format.md'           = @('dev')
        'docs\unlockables.md'      = @('dev')
        'docs\report.md'           = @('dev')
        'tests\fixture.sav'        = @('dev')
        'tests\cli_test.py'        = @('dev')
        'tests\roundtrip_test.py'  = @('dev')
        'tests\registry_test.py'   = @('dev')
        'tools\backup.ps1'         = @('dev')
        'tools\package.ps1'        = @('dev')
    }

    $missing = @()
    foreach ($rel in $manifest.Keys) {
        if ($manifest[$rel] -notcontains $Target) { continue }
        $src = Join-Path $root $rel
        if (-not (Test-Path $src)) { $missing += $rel; continue }
        $dest = Join-Path $stage $rel
        $parent = Split-Path $dest -Parent
        if (-not (Test-Path $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        Copy-Item $src $dest
    }
    if ($missing) { Write-Warning "not found, skipped: $($missing -join ', ')" }
}

# --------------------------------------------------------- 3. leak check

# Nothing personal, third-party, or game-derived may ship. .exe is allowed
# only in the exe target (where Unlock.exe is the payload).
$leaked = Get-ChildItem $stage -Recurse -File | Where-Object {
    ($_.Extension -eq '.sav' -and $_.Name -ne 'fixture.sav') -or
    $_.Name -like 'CoreSave*' -or
    ($_.Extension -eq '.exe' -and $Target -ne 'exe') -or
    $_.Name -like '*.bak.*' -or
    $_.FullName -like '*__pycache__*'
}
if ($leaked) {
    throw "refusing to package - unexpected files: $($leaked.Name -join ', ')"
}

# --------------------------------------------------------------- 4. zip

$zip = Join-Path $dist "$Name.zip"
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $zip

$files = Get-ChildItem $stage -Recurse -File
$kb = [math]::Round((($files | Measure-Object Length -Sum).Sum) / 1KB, 1)
Write-Host "Packaged [$Target] $($files.Count) files, $kb KB" -ForegroundColor Green
Write-Host "  folder: $stage"
Write-Host "  zip:    $zip  ($([math]::Round((Get-Item $zip).Length/1KB,1)) KB)"
Write-Host "  sha256: $((Get-FileHash $zip -Algorithm SHA256).Hash)"
Write-Host ""

# -------------------------------------------- 5. verify from clean extract

Write-Host "Verifying the zip runs standalone..." -ForegroundColor Cyan
$probe = Join-Path ([System.IO.Path]::GetTempPath()) "metsave-verify-$(Get-Random)"
try {
    Expand-Archive -Path $zip -DestinationPath $probe
    Push-Location $probe
    try {
        if ($Target -eq 'dev') {
            $out = & $PythonExe tests\cli_test.py 2>&1
            if ($LASTEXITCODE -ne 0) {
                $out | Select-Object -Last 12
                throw "packaged copy failed its own tests"
            }
            Write-Host "  $($out | Select-Object -Last 1)" -ForegroundColor Green
        } elseif ($Target -eq 'exe') {
            $exePath = Join-Path $probe 'Unlock.exe'
            $out = & $exePath --help 2>&1
            if ($LASTEXITCODE -ne 0) {
                $out | Select-Object -Last 12
                throw "exe --help failed"
            }
            # Help must list the public commands. Order is not fixed, so check
            # membership rather than a single ordered pattern.
            $joined = $out -join "`n"
            foreach ($cmd in 'status','all','skulls','missions','enable-skull',
                             'debug-menu','registry') {
                if ($joined -notmatch [regex]::Escape($cmd)) {
                    throw "exe --help missing command: $cmd"
                }
            }
            # Maintenance commands are hidden from help but must still run.
            foreach ($cmd in 'restore','remove-tag','dump-save') {
                if ($joined -match "^\s+$([regex]::Escape($cmd))\s{2,}\S") {
                    throw "exe --help should not advertise '$cmd'"
                }
                $null = & $exePath $cmd --help 2>&1
                if ($LASTEXITCODE -ne 0) {
                    throw "hidden command '$cmd' no longer runs in the exe"
                }
            }
            # registry needs the fixture to open; use the repo copy for verify only.
            $fixture = Join-Path $root 'tests\fixture.sav'
            if (Test-Path $fixture) {
                $regOut = & $exePath --save $fixture registry --json 2>&1
                if ($LASTEXITCODE -ne 0) {
                    $regOut | Select-Object -Last 12
                    throw "exe registry failed"
                }
                try { $null = ($regOut -join "`n") | ConvertFrom-Json }
                catch { throw "exe registry --json did not return valid JSON" }
                Write-Host "  exe runs standalone (--help + registry JSON both good)" -ForegroundColor Green
            } else {
                Write-Host "  exe --help good; skipped registry check (fixture missing)" -ForegroundColor Yellow
            }
        } else {
            $out = & $PythonExe unlock.py registry 2>&1
            if ($LASTEXITCODE -ne 0) {
                $out | Select-Object -Last 12
                throw "user package failed to run"
            }
            Write-Host "  runs standalone" -ForegroundColor Green
        }
    } finally { Pop-Location }
} finally {
    Remove-Item $probe -Recurse -Force -ErrorAction SilentlyContinue
}
