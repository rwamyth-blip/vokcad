#Requires -Version 5.1
<#
.SYNOPSIS
    vokcad installer for Windows 10/11 (x64).

.DESCRIPTION
    Runs the documented setup steps in order:
      1  check Windows 10/11, 64-bit
      2  check git, Python 3.9+ and Cargo
      3  create .venv and upgrade pip
      4  pip install -e .   (maturin builds the Rust extension)
      5  cargo build --release -p cadcraft
      6  generate the four example drawings into out\
      7  (optional, -Render) install matplotlib/pillow and render PNGs
      8  run tests\test_cadcraft.py

    A log is written to install-vokcad.log in the repository root.

.PARAMETER Render
    Also install the render extras and write PNG previews to out\.

.PARAMETER SkipBuild
    Skip the explicit cargo build (pip install already builds the extension).

.PARAMETER SkipTests
    Skip the test suite.

.EXAMPLE
    .\scripts\install-vokcad.ps1 -Render
#>
[CmdletBinding()]
param(
    [switch]$Render,
    [switch]$SkipBuild,
    [switch]$SkipTests
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root 'install-vokcad.log'
$script:stepNo = 0
$script:results = New-Object System.Collections.ArrayList
$script:failed = $false
$script:py = $null
$script:venvPy = $null

function Write-Log {
    param([string]$Text, [string]$Color = 'Gray')
    Write-Host $Text -ForegroundColor $Color
    Add-Content -Path $log -Value ("{0}  {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Text) -Encoding UTF8
}

function Step {
    param([string]$Title)
    $script:stepNo++
    Write-Host ''
    Write-Host ("[{0}] {1}" -f $script:stepNo, $Title) -ForegroundColor Cyan
    Write-Log ("STEP {0}: {1}" -f $script:stepNo, $Title)
}

function Record {
    param([string]$Name, [string]$Status, [string]$Detail = '')
    [void]$script:results.Add([pscustomobject]@{ Step = $Name; Status = $Status; Detail = $Detail })
}

function Run-Step {
    param([string]$Title, [scriptblock]$Body)
    Step $Title
    try {
        & $Body
        Record $Title 'PASS'
    } catch {
        $script:failed = $true
        Record $Title 'FAIL' $_.Exception.Message
        Write-Log ("  FAILED: " + $_.Exception.Message) 'Red'
        throw
    }
}

Set-Location $root
Set-Content -Path $log -Value ("vokcad installer  {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) -Encoding UTF8

Write-Host ''
Write-Host '==================================================' -ForegroundColor DarkGray
Write-Host '  vokcad installer  (Windows 10 / 11, x64)' -ForegroundColor Green
Write-Host '==================================================' -ForegroundColor DarkGray
Write-Host ("  folder: {0}" -f $root)
Write-Host ''

try {
    Run-Step 'Windows 10/11 x64' {
        if (-not [Environment]::Is64BitOperatingSystem) { throw 'A 64-bit Windows is required.' }
        $v = [Environment]::OSVersion.Version
        if ($v.Major -lt 10) { throw ("Windows 10 or 11 is required (found {0})." -f $v) }
        Write-Log ("  OS version {0}" -f $v)
    }

    Run-Step 'Check git, Python 3.9+, Cargo' {
        if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
            throw 'git not found. Install Git for Windows: https://git-scm.com/download/win'
        }
        Write-Log ("  git    " + (& git --version))

        $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
        if ($pyLauncher) {
            $exeOut = & py -3 -c "import sys; print(sys.executable)" 2>$null
            $exe = ($exeOut | Where-Object { $_ } | Select-Object -First 1)
            if ($LASTEXITCODE -eq 0 -and $exe -and (Test-Path ($exe.Trim()))) { $script:py = $exe.Trim() }
        }
        if (-not $script:py) {
            $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
            if ($pythonCmd) { $script:py = $pythonCmd.Source }
        }
        if (-not $script:py) {
            throw 'Python not found. Install Python 3.9+ from https://www.python.org/downloads/windows/ and tick "Add python.exe to PATH".'
        }
        $verOut = & $script:py -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        $ver = ($verOut | Where-Object { $_ } | Select-Object -First 1)
        if ($LASTEXITCODE -ne 0 -or -not $ver) { throw 'Python did not run.' }
        $ver = $ver.Trim()
        $parts = $ver.Split('.')
        if ([int]$parts[0] -lt 3 -or ([int]$parts[0] -eq 3 -and [int]$parts[1] -lt 9)) {
            throw ("Python 3.9 or newer is required (found {0})." -f $ver)
        }
        Write-Log ("  python {0}  ({1})" -f $ver, $script:py)

        if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
            throw 'Cargo not found. Install Rust from https://rustup.rs and reopen the window.'
        }
        Write-Log ("  cargo  " + (& cargo --version))
    }

    Run-Step 'Create .venv and upgrade pip' {
        $venv = Join-Path $root '.venv'
        $venvPy = Join-Path $venv 'Scripts\python.exe'
        if (-not (Test-Path $venvPy)) {
            Write-Log '  creating .venv ...'
            & $script:py -m venv $venv
            if ($LASTEXITCODE -ne 0) { throw 'python -m venv failed.' }
        } else {
            Write-Log '  .venv already exists'
        }
        if (-not (Test-Path $venvPy)) { throw '.venv\Scripts\python.exe not found after creating the venv.' }
        $script:venvPy = $venvPy
        & $venvPy -m pip install --upgrade pip --disable-pip-version-check -q
        if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
    }

    Run-Step 'Install the package (pip install -e .)' {
        & $script:venvPy -m pip install --disable-pip-version-check -e $root
        if ($LASTEXITCODE -ne 0) {
            throw 'pip install -e . failed. Check the network and that Cargo is on PATH.'
        }
    }

    if ($SkipBuild) {
        Write-Log '  (cargo build skipped: -SkipBuild)' 'Yellow'
        Record 'Build Rust core' 'SKIP' '-SkipBuild'
    } else {
        Run-Step 'Build Rust core (cargo build --release -p cadcraft)' {
            & cargo build --release -p cadcraft
            if ($LASTEXITCODE -ne 0) { throw 'cargo build failed.' }
        }
    }

    Run-Step 'Generate example drawings into out\' {
        $out = Join-Path $root 'out'
        if (-not (Test-Path $out)) { New-Item -ItemType Directory -Path $out | Out-Null }
        $jobs = @(
            @('-m', 'cadcraft.floorplan', (Join-Path $out 'house_plan.dxf')),
            @('-m', 'cadcraft.houseplan', (Join-Path $out 'golden_house.dxf')),
            @('-m', 'cadcraft.houseplan', (Join-Path $out 'golden_house_th.dxf'), '--thai'),
            @('-m', 'cadcraft.perspective', (Join-Path $out 'tandem3.dxf'))
        )
        foreach ($j in $jobs) {
            Write-Log ("  python " + ($j -join ' '))
            & $script:venvPy @j
            if ($LASTEXITCODE -ne 0) { throw ("Command failed: " + ($j -join ' ')) }
        }
        foreach ($f in @('house_plan.dxf', 'golden_house.dxf', 'golden_house_th.dxf', 'tandem3.dxf')) {
            $p = Join-Path $out $f
            if (-not (Test-Path $p) -or (Get-Item $p).Length -lt 1000) {
                throw ("Missing or empty drawing: " + $p)
            }
        }
    }

    if ($Render) {
        Run-Step 'Render PNG previews' {
            & $script:venvPy -m pip install --disable-pip-version-check -q matplotlib pillow
            if ($LASTEXITCODE -ne 0) { throw 'Could not install matplotlib/pillow.' }
            & $script:venvPy (Join-Path $root 'tests\render_draft.py') (Join-Path $root 'out\house_plan.dxf') (Join-Path $root 'out\house_plan.png')
            if ($LASTEXITCODE -ne 0) { throw 'render_draft.py failed.' }
            & $script:venvPy (Join-Path $root 'tests\render_perspective.py') (Join-Path $root 'out\tandem3.dxf') (Join-Path $root 'out\tandem3.png') '--masks'
            if ($LASTEXITCODE -ne 0) { throw 'render_perspective.py failed.' }
        }
    } else {
        Write-Log '  (render skipped; pass -Render to write PNG previews)' 'Yellow'
        Record 'Render PNG previews' 'SKIP' '-Render not given'
    }

    if ($SkipTests) {
        Write-Log '  (tests skipped: -SkipTests)' 'Yellow'
        Record 'Run tests' 'SKIP' '-SkipTests'
    } else {
        Run-Step 'Run tests\test_cadcraft.py' {
            & $script:venvPy (Join-Path $root 'tests\test_cadcraft.py')
            if ($LASTEXITCODE -ne 0) { throw 'The test suite reported failures.' }
        }
    }
} catch {
    # the failing step already logged and recorded the error
}

Write-Host ''
Write-Host '------------------ SUMMARY ------------------' -ForegroundColor DarkGray
foreach ($r in $script:results) {
    $color = 'Gray'
    if ($r.Status -eq 'PASS') { $color = 'Green' }
    elseif ($r.Status -eq 'FAIL') { $color = 'Red' }
    elseif ($r.Status -eq 'SKIP') { $color = 'Yellow' }
    Write-Host ("  {0,-4} {1,-58} {2}" -f $r.Status, $r.Step, $r.Detail) -ForegroundColor $color
}
Write-Host ("  log: {0}" -f $log)
if ($script:failed) {
    Write-Host '  RESULT: FAILED' -ForegroundColor Red
    exit 1
}
Write-Host '  RESULT: vokcad is installed.' -ForegroundColor Green
if (-not $Render) { Write-Host '  Tip: run again with -Render to also write PNG previews.' -ForegroundColor DarkGray }
exit 0
