#Requires -Version 5.1
<#
.SYNOPSIS
    Download and verify DeepSeek Harness for Windows x64 from the official feed.

.DESCRIPTION
    Reads https://download.deepseek.com/dsh-desk/feeds/win-x64/<channel>.yml --
    the same update feed the DeepSeek Harness desktop app uses -- takes the
    installer URL and SHA-512 it names, downloads it, checks size and SHA-512,
    and optionally runs it.

    This script never guesses a download address: if the feed cannot be read or
    the hash does not match, it stops without installing anything.

.PARAMETER Channel
    Feed channel file name without .yml. Default: stable.

.PARAMETER Install
    Run the verified installer after downloading.

.PARAMETER Silent
    With -Install, pass /S to the installer.

.PARAMETER DryRun
    Only read the feed and show version / URL / size. Download nothing.

.PARAMETER OutDir
    Folder for the downloaded installer. Default: %USERPROFILE%\Downloads

.EXAMPLE
    .\scripts\install-deepseek-harness.ps1
    .\scripts\install-deepseek-harness.ps1 -Install
#>
[CmdletBinding()]
param(
    [string]$Channel = 'stable',
    [switch]$Install,
    [switch]$Silent,
    [switch]$DryRun,
    [string]$OutDir = ''
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root 'deepseek-harness.log'
$feed = "https://download.deepseek.com/dsh-desk/feeds/win-x64/$Channel.yml"

function Write-Log {
    param([string]$Text, [string]$Color = 'Gray')
    Write-Host $Text -ForegroundColor $Color
    Add-Content -Path $log -Value ("{0}  {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Text) -Encoding UTF8
}

Set-Content -Path $log -Value ("deepseek-harness download  {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -Encoding UTF8
Write-Host ''
Write-Host '==================================================' -ForegroundColor DarkGray
Write-Host '  DeepSeek Harness - Windows x64 downloader' -ForegroundColor Cyan
Write-Host '==================================================' -ForegroundColor DarkGray
Write-Host ''

if (-not [Environment]::Is64BitOperatingSystem) {
    Write-Log '  FAILED: a 64-bit Windows is required.' 'Red'
    exit 1
}

try {
    # Windows PowerShell 5.1 defaults to old TLS; the CDN needs 1.2+
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    } catch { }

    Write-Log ("  feed: " + $feed)
    $body = $null
    for ($try = 1; $try -le 3 -and -not $body; $try++) {
        try {
            $resp = Invoke-WebRequest -Uri $feed -UseBasicParsing -TimeoutSec 30
            $raw = $resp.Content
            # Windows PowerShell 5.1 hands back byte[] for a text/yaml body; decode it.
            if ($raw -is [byte[]]) { $body = [System.Text.Encoding]::UTF8.GetString($raw) }
            else { $body = [string]$raw }
        } catch {
            if ($try -eq 3) { throw ("Cannot read feed: " + $_.Exception.Message) }
            Start-Sleep -Seconds 2
        }
    }

    $mVer = [regex]::Match($body, '(?m)^version:\s*(\S+)\s*$')
    $mUrl = [regex]::Match($body, 'https://download\.deepseek\.com/[^\s]+?\.exe')
    $mSize = [regex]::Match($body, '(?m)^\s+size:\s*(\d+)')
    $mSha = [regex]::Match($body, 'sha512:\s*(?:[>|]-?\s*\r?\n\s*)?([A-Za-z0-9+/=]{20,})')

    if (-not ($mVer.Success -and $mUrl.Success -and $mSize.Success -and $mSha.Success)) {
        throw 'Feed did not contain version/url/size/sha512.'
    }

    $version = $mVer.Groups[1].Value
    $url = $mUrl.Value
    $size = [int64]$mSize.Groups[1].Value
    $shaB64 = $mSha.Groups[1].Value

    Write-Log ("  version : " + $version)
    Write-Log ("  url     : " + $url)
    Write-Log ("  size    : {0:N0} bytes ({1:N0} MB)" -f $size, ($size / 1MB))
    Write-Log ("  sha512  : " + $shaB64)

    if ($DryRun) {
        Write-Log '  dry run: nothing downloaded.' 'Yellow'
        exit 0
    }

    if ($OutDir) {
        $folder = $OutDir
    } else {
        $folder = Join-Path $env:USERPROFILE 'Downloads'
    }
    if (-not (Test-Path $folder)) { New-Item -ItemType Directory -Path $folder -Force | Out-Null }
    $file = Join-Path $folder ([System.IO.Path]::GetFileName($url))

    $expectedHex = ([BitConverter]::ToString([Convert]::FromBase64String($shaB64))).Replace('-', '')
    $already = $false
    if (Test-Path $file) {
        if ((Get-Item $file).Length -eq $size) {
            $have = (Get-FileHash -Algorithm SHA512 -Path $file).Hash
            if ($have -ieq $expectedHex) { $already = $true }
        }
    }

    if ($already) {
        Write-Log ("  already downloaded and verified: " + $file) 'Green'
    } else {
        $part = $file + '.part'
        if (Test-Path $part) { Remove-Item -Force $part -ErrorAction SilentlyContinue }
        Write-Log '  downloading ...'
        $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
        if ($curl) {
            & curl.exe -L --fail --retry 3 --silent --show-error -o $part $url
            if ($LASTEXITCODE -ne 0) { throw ("curl failed with exit code {0}." -f $LASTEXITCODE) }
        } else {
            $old = $ProgressPreference
            $ProgressPreference = 'Continue'
            Invoke-WebRequest -Uri $url -OutFile $part -UseBasicParsing -TimeoutSec 1800
            $ProgressPreference = $old
        }

        $actualSize = (Get-Item $part).Length
        if ($actualSize -ne $size) {
            Remove-Item -Force $part -ErrorAction SilentlyContinue
            throw ("Size mismatch: got {0}, feed says {1}." -f $actualSize, $size)
        }
        $actualHex = (Get-FileHash -Algorithm SHA512 -Path $part).Hash
        if ($actualHex -ine $expectedHex) {
            Remove-Item -Force $part -ErrorAction SilentlyContinue
            throw 'SHA-512 mismatch: the downloaded file is not the one the feed names.'
        }
        Move-Item -Path $part -Destination $file -Force
        Write-Log ("  verified SHA-512: " + $file) 'Green'
    }

    if ($Install) {
        Write-Log '  starting the installer ...'
        if ($Silent) {
            Start-Process -FilePath $file -ArgumentList '/S' -Wait
        } else {
            Start-Process -FilePath $file
        }
        Write-Log '  installer launched.' 'Green'
    } else {
        Write-Log '  installer NOT run (pass -Install to run it).' 'Yellow'
    }

    Write-Log ''
    Write-Log ("  file: " + $file) 'White'
    Write-Log ("  log : " + $log)
    exit 0
} catch {
    Write-Log ("  FAILED: " + $_.Exception.Message) 'Red'
    exit 1
}
