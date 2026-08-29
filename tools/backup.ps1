#Requires -Version 5.1
[CmdletBinding()]
param(
    [string]$Label = '',
    [string]$SaveDir = "$env:LOCALAPPDATA\Meteorite\Saved\SaveGames",
    # Repo root, not tools\ - this script lives one level down.
    [string]$BackupRoot = (Join-Path (Split-Path $PSScriptRoot -Parent) 'backups')
)

$ErrorActionPreference = 'Stop'

$targets = @('Progress.sav', 'CoreSave_0.sav')

$stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMdd-HHmmssZ')
$dirName = if ($Label) { "$stamp-$Label" } else { $stamp }
$dest = Join-Path $BackupRoot $dirName

if (Test-Path $dest) { throw "Backup target already exists: $dest" }
New-Item -ItemType Directory -Path $dest -Force | Out-Null

$running = Get-Process | Where-Object { $_.ProcessName -match 'Meteorite|Halo' }
if ($running) {
    Write-Warning "Game process appears to be running: $($running.ProcessName -join ', '). Save may be mid-write."
}

$lines = [System.Collections.Generic.List[string]]::new()
$lines.Add("# Meteorite save backup")
$lines.Add("utc:      $stamp")
$lines.Add("label:    $(if ($Label) { $Label } else { '(none)' })")
$lines.Add("source:   $SaveDir")
$lines.Add("")

foreach ($name in $targets) {
    $src = Join-Path $SaveDir $name
    if (-not (Test-Path $src)) {
        Write-Warning "Missing source file, skipping: $src"
        $lines.Add("MISSING  $name")
        continue
    }

    Copy-Item -LiteralPath $src -Destination (Join-Path $dest $name) -Force

    $srcHash = (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash
    $dstHash = (Get-FileHash -LiteralPath (Join-Path $dest $name) -Algorithm SHA256).Hash
    if ($srcHash -ne $dstHash) { throw "Hash mismatch after copy for $name" }

    $size = (Get-Item -LiteralPath $src).Length
    $mtime = (Get-Item -LiteralPath $src).LastWriteTimeUtc.ToString('yyyy-MM-ddTHH:mm:ssZ')
    $lines.Add("$srcHash  $name")
    $lines.Add("    bytes:   $size")
    $lines.Add("    mtimeUtc:$mtime")

    Write-Host ("{0,-16} {1,8} bytes  {2}" -f $name, $size, $srcHash)
}

$checksums = Join-Path $dest 'checksums.txt'
Set-Content -LiteralPath $checksums -Value $lines -Encoding utf8

Write-Host ""
Write-Host "Backup written to: $dest"
Write-Host "Checksums:         $checksums"
