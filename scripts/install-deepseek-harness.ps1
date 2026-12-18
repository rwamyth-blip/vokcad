#Requires -Version 5.1
<#
.SYNOPSIS
    Download and verify DeepSeek Harness for Windows or macOS from the official feed.

.DESCRIPTION
    Reads the official update feed the DeepSeek Harness desktop app uses, takes
    the installer URL, size and SHA-512 it names, downloads it, checks both, and
    only then puts it in place. Nothing is guessed: if the feed is unreadable or
    the hash differs, the script stops.

    Feeds that exist (checked 2026-12-18):
      win-x64    https://download.deepseek.com/dsh-desk/feeds/win-x64/stable.yml
                 -> deepseek-harness-<version>-win-x64.exe
      mac-arm64  https://download.deepseek.com/dsh-desk/feeds/mac-arm64/stable-mac.yml
                 -> deepseek-harness-<version>-mac-arm64.zip

    There is no official desktop feed for Windows arm64, macOS x64 (Intel),
    Linux or iOS at those paths. Use -List to see what the feeds currently
    offer; use -Platform to fetch a package for another machine.

.PARAMETER Channel
    Feed channel file name without the suffix. Default: stable.

.PARAMETER Platform
    auto (default: the machine running the script), win-x64 or mac-arm64.

.PARAMETER Install
    On the matching machine, run the installer (Windows) or extract the zip
    (macOS). Elsewhere it does nothing and only the download happens.

.PARAMETER Silent
    With -Install on Windows, pass /S to the installer.

.PARAMETER DryRun
    Only read the feed and show version / URL / size. Download nothing.

.PARAMETER List
    Show every known feed: version, size and URL. Download nothing.

.PARAMETER OutDir
    Folder for the downloaded file. Default: %USERPROFILE%\Downloads

.EXAMPLE
    .\scripts\install-deepseek-harness.ps1
    .\scripts\install-deepseek-harness.ps1 -Platform mac-arm64 -OutDir D:\transfers
#>
[CmdletBinding()]
param(
    [string]$Channel = 'stable',
    [ValidateSet('auto', 'win-x64', 'mac-arm64')]
    [string]$Platform = 'auto',
    [switch]$Install,
    [switch]$Silent,
    [switch]$DryRun,
    [switch]$List,
    [string]$OutDir = ''
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root 'deepseek-harness.log'
$feedsBase = 'https://download.deepseek.com/dsh-desk/feeds'
$knownPlatforms = @('win-x64', 'mac-arm64')

function Write-Log {
    param([string]$Text, [string]$Color = 'Gray')
    Write-Host $Text -ForegroundColor $Color
    Add-Content -Path $log -Value ("{0}  {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Text) -Encoding UTF8
}

function Get-FeedUrl {
    param([string]$Plat, [string]$Chan)
    if ($Plat -eq 'win-x64') { return "$feedsBase/win-x64/$Chan.yml" }
    if ($Plat -eq 'mac-arm64') { return "$feedsBase/mac-arm64/$Chan-mac.yml" }
    throw ("No official desktop feed for '{0}'." -f $Plat)
}

function Get-CurrentPlatform {
    if ($env:OS -eq 'Windows_NT') {
        if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64' -or $env:PROCESSOR_ARCHITEW6432 -eq 'ARM64') { return 'win-arm64' }
        return 'win-x64'
    }
    $osName = ''
    try { $osName = (& uname -s 2>$null) } catch { }
    if ($osName -eq 'Darwin') {
        $arch = ''
        try { $arch = (& uname -m 2>$null) } catch { }
        if ($arch -eq 'arm64') { return 'mac-arm64' }
        return 'mac-x64'
    }
    return 'unsupported'
}

function Read-Feed {
    param([string]$Url)
    for ($try = 1; $try -le 3; $try++) {
        try {
            $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 30
            $raw = $resp.Content
            # Windows PowerShell 5.1 hands back byte[] for a text/yaml body; decode it.
            if ($raw -is [byte[]]) { return [System.Text.Encoding]::UTF8.GetString($raw) }
            return [string]$raw
        } catch {
            if ($try -eq 3) { throw ("Cannot read feed {0}: {1}" -f $Url, $_.Exception.Message) }
            Start-Sleep -Seconds 2
        }
    }
}

function ConvertTo-FeedInfo {
    param([string]$Body)
    $mVer = [regex]::Match($Body, '(?m)^version:\s*(\S+)\s*$')
    $mUrl = [regex]::Match($Body, 'https://download\.deepseek\.com/[^\s]+?\.(?:exe|zip|dmg)')
    $mSize = [regex]::Match($Body, '(?m)^\s+size:\s*(\d+)')
    $mSha = [regex]::Match($Body, 'sha512:\s*(?:[>|]-?\s*\r?\n\s*)?([A-Za-z0-9+/=]{20,})')
    if (-not ($mVer.Success -and $mUrl.Success -and $mSize.Success -and $mSha.Success)) {
        throw 'Feed did not contain version/url/size/sha512.'
    }
    return [pscustomobject]@{
        Version = $mVer.Groups[1].Value
        Url = $mUrl.Value
        Size = [int64]$mSize.Groups[1].Value
        Sha512 = $mSha.Groups[1].Value
    }
}

Set-Content -Path $log -Value ("deepseek-harness download  {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -Encoding UTF8
Write-Host ''
Write-Host '==================================================' -ForegroundColor DarkGray
Write-Host '  DeepSeek Harness - official feed downloader' -ForegroundColor Cyan
Write-Host '==================================================' -ForegroundColor DarkGray
Write-Host ''

try {
    # Windows PowerShell 5.1 defaults to old TLS; the CDN needs 1.2+
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }

    if ($List) {
        foreach ($p in $knownPlatforms) {
            $url = Get-FeedUrl -Plat $p -Chan $Channel
            Write-Host ("[{0}]" -f $p) -ForegroundColor Cyan
            try {
                $info = ConvertTo-FeedInfo -Body (Read-Feed -Url $url)
                Write-Log ("  version : " + $info.Version)
                Write-Log ("  size    : {0:N0} bytes ({1:N0} MB)" -f $info.Size, ($info.Size / 1MB))
                Write-Log ("  url     : " + $info.Url)
            } catch {
                Write-Host ("  no feed: " + $_.Exception.Message) -ForegroundColor Yellow
            }
            Write-Host ''
        }
        Write-Log 'Only win-x64 and mac-arm64 publish desktop feeds.'
        exit 0
    }

    if ($Platform -eq 'auto') { $Platform = Get-CurrentPlatform }
    if ($knownPlatforms -notcontains $Platform) {
        throw ("No official desktop feed for '{0}'. Available: {1}. Use -Platform win-x64 or -Platform mac-arm64 to fetch a package for another machine." -f $Platform, ($knownPlatforms -join ', '))
    }

    $feed = Get-FeedUrl -Plat $Platform -Chan $Channel
    Write-Log ("  platform: " + $Platform)
    Write-Log ("  feed    : " + $feed)
    $info = ConvertTo-FeedInfo -Body (Read-Feed -Url $feed)

    Write-Log ("  version : " + $info.Version)
    Write-Log ("  url     : " + $info.Url)
    Write-Log ("  size    : {0:N0} bytes ({1:N0} MB)" -f $info.Size, ($info.Size / 1MB))
    Write-Log ("  sha512  : " + $info.Sha512)

    if ($DryRun) {
        Write-Log '  dry run: nothing downloaded.' 'Yellow'
        exit 0
    }

    if ($OutDir) { $folder = $OutDir } else { $folder = Join-Path $env:USERPROFILE 'Downloads' }
    if (-not (Test-Path $folder)) { New-Item -ItemType Directory -Path $folder -Force | Out-Null }
    $file = Join-Path $folder ([System.IO.Path]::GetFileName($info.Url))

    $expectedHex = ([BitConverter]::ToString([Convert]::FromBase64String($info.Sha512))).Replace('-', '')
    $already = $false
    if (Test-Path $file) {
        if ((Get-Item $file).Length -eq $info.Size) {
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
        if (-not $curl) { $curl = Get-Command curl -ErrorAction SilentlyContinue }
        if ($curl) {
            & $curl.Source -L --fail --retry 3 --silent --show-error -o $part $info.Url
            if ($LASTEXITCODE -ne 0) { throw ("curl failed with exit code {0}." -f $LASTEXITCODE) }
        } else {
            $old = $ProgressPreference
            $ProgressPreference = 'Continue'
            Invoke-WebRequest -Uri $info.Url -OutFile $part -UseBasicParsing -TimeoutSec 1800
            $ProgressPreference = $old
        }

        $actualSize = (Get-Item $part).Length
        if ($actualSize -ne $info.Size) {
            Remove-Item -Force $part -ErrorAction SilentlyContinue
            throw ("Size mismatch: got {0}, feed says {1}." -f $actualSize, $info.Size)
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
        if ($Platform -eq 'win-x64' -and $env:OS -eq 'Windows_NT') {
            Write-Log '  starting the installer ...'
            if ($Silent) { Start-Process -FilePath $file -ArgumentList '/S' -Wait }
            else { Start-Process -FilePath $file }
            Write-Log '  installer launched.' 'Green'
        } elseif ($Platform -eq 'mac-arm64' -and (Get-CurrentPlatform) -eq 'mac-arm64') {
            $dir = Join-Path $folder ([System.IO.Path]::GetFileNameWithoutExtension($file))
            Expand-Archive -Path $file -DestinationPath $dir -Force
            $app = Get-ChildItem -Path $dir -Recurse -Directory -Filter '*.app' -ErrorAction SilentlyContinue | Select-Object -First 1
            Write-Log ("  extracted to " + $dir)
            if ($app) { & open $app.FullName }
        } else {
            Write-Log ("  downloaded for {0}; run -Install on that machine (or transfer the file)." -f $Platform) 'Yellow'
        }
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
