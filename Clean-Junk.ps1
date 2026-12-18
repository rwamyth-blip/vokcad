<#
.SYNOPSIS
  ลบไฟล์ขยะใน D:\PYWWW\vihokai_com_complete\ai_super_platform แบบปลอดภัย
.DESCRIPTION
  - โหมด default = DryRun (ไม่ลบจริง แค่รายงาน)
  - -Confirm  = ถามทีละไฟล์/โฟลเดอร์ก่อนลบ
  - -Force    = ลบทันที (ใช้เมื่อมั่นใจแล้วเท่านั้น)
  - สร้าง log CSV ทุกครั้งที่รัน
.EXAMPLE
  .\Clean-Junk.ps1                       # dry-run
  .\Clean-Junk.ps1 -Confirm              # ถามก่อนลบ
  .\Clean-Junk.ps1 -Force                # ลบจริง
#>

[CmdletBinding()]
param(
    [string]$Root = "D:\PYWWW\vihokai_com_complete\ai_super_platform",
    [switch]$Confirm,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$stamp   = Get-Date -Format "yyyyMMdd-HHmmss"
$logDir  = Join-Path $Root "logs"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
$logCsv  = Join-Path $logDir "junk-report-$stamp.csv"
$logTxt  = Join-Path $logDir "junk-report-$stamp.txt"

# ---------- รายการไฟล์ขยะ (relative path) ----------
$junkFiles = @(
    # 1) ไฟล์ใหญ่ผิดปกติ
    "write_script.py"
    "_ollama_pull_llama70b.log"
    "_ollama_pull_llama70b_retry.log"
    "_framer_loc_groups.json"
    "_framer_translations.json"

    # 2) ไฟล์ชื่อเพี้ยน
    "###"
    "System.IO.StreamWriter"
    "new 1.txt"
    "page (1).tsx"

    # 3) log / error เก่า
    "error.txt"
    "mcp_error.txt"
    "requests.txt"
    "response.txt"
    "push.log"
    "r.log"
    "u.log"
    "_gs10_err.log"
    "_gs10_out.log"
    "_v.log"
    "_v2.log"
    "_v3.log"
    "_ssr.log"
    "_rebuild_branding.log"
    "_framer_translate.log"
    "_vc_eb_err2.log"
    "_vc_eb_out2.log"
    "_ollama_pull.log"
    "_ollama_pull2.log"
    "_dash_probe.txt"
    "_diag_http.txt"
    "_st2.txt"
    "_t.json"
    "_stream.json"
    "_mcp_probe_out.txt"
    "_mcp2_gw.err"
    "_mcp2_gw.out"
    "_hubspot_token.tmp"
    "tmp-apply-ds.ps1"
    "patch.py"
    "_worker_deployed.js"

    # 4) backup .mcp.json เก่า (เก็บตัวหลักไว้)
    ".mcp.json.bak"
    ".mcp.json.bak-20261007-212046-mcp3-enable"
    ".mcp.json.bak-20261007-212302-mcp3-7422"
    ".mcp.json.bak-20261009-enable-ollama"
    ".mcp.json.bak-20261024220915-codesky-add"
)

# ---------- ไฟล์ที่ match ด้วย wildcard (probe/test/mcp log) ----------
$junkPatterns = @(
    "_mcp_74*.err"
    "_mcp_74*.log"
    "_mcp2_*.txt"
    "_probe_*.py"
    "_probe_*.ps1"
    "_probe_*.mjs"
    "_diag_*.py"
    "_diag_*.ps1"
    "_diag_*.txt"
    "_test_*.py"
    "_test_*.ps1"
    "_tv_probe_*.py"
    "_tv_verify*.py"
    "_cmp_mcp*.ps1"
    "_find_lock*.ps1"
    "test_debug_plans.py"
    "test_final_plans.py"
    "test_pro_free_plans.py"
)

# ---------- โฟลเดอร์ขยะ ----------
$junkDirs = @(
    "###"
    "_scratch_removed"
    "_mcp_quarantine_20261002-011624"
    "_mcp_quarantine_20261002-011808"
    "_pre_restore_backup_20261002-024216"
    "_cf_backup_20260926"
    "_awesome_copilot_backup_20261027"
    "_qdrant_backup_20261006"
    ".vercel.bak-task"
    ".venv-1"
    ".pytest_cache"
    ".ruff_cache"
    ".wrangler"
    "f"
    "Zip"
)

# ---------- ประกอบรายการเป้าหมาย ----------
$targets = New-Object System.Collections.Generic.List[object]

function Add-Target($path, $kind) {
    if (Test-Path -LiteralPath $path) {
        $item = Get-Item -LiteralPath $path -Force
        $size = 0
        if ($kind -eq "File") { $size = $item.Length }
        elseif ($kind -eq "Dir") {
            try {
                $size = (Get-ChildItem -LiteralPath $path -Recurse -Force -ErrorAction SilentlyContinue |
                         Measure-Object -Property Length -Sum).Sum
                if (-not $size) { $size = 0 }
            } catch { $size = 0 }
        }
        $targets.Add([pscustomobject]@{
            Kind = $kind
            Path = $path
            SizeBytes = [int64]$size
            SizeMB = [math]::Round(($size/1MB), 3)
        })
    }
}

foreach ($rel in $junkFiles)   { Add-Target (Join-Path $Root $rel) "File" }
foreach ($pat in $junkPatterns) {
    Get-ChildItem -LiteralPath $Root -Filter $pat -File -Force -ErrorAction SilentlyContinue |
        ForEach-Object { Add-Target $_.FullName "File" }
}
foreach ($rel in $junkDirs)    { Add-Target (Join-Path $Root $rel) "Dir" }

# ---------- รายงาน ----------
$totalMB = [math]::Round((($targets | Measure-Object SizeBytes -Sum).Sum / 1MB), 2)
Write-Host ""
Write-Host "=== JUNK REPORT ($stamp) ===" -ForegroundColor Cyan
Write-Host "Root  : $Root"
Write-Host "Found : $($targets.Count) items"
Write-Host "Total : $totalMB MB"
Write-Host ""

$targets | Sort-Object SizeBytes -Descending |
    Format-Table Kind, SizeMB, Path -AutoSize | Out-String | Write-Host

$targets | Export-Csv -Path $logCsv -NoTypeInformation -Encoding UTF8
$targets | Format-Table -AutoSize | Out-File -FilePath $logTxt -Encoding UTF8

Write-Host "Report saved:" -ForegroundColor Green
Write-Host "  $logCsv"
Write-Host "  $logTxt"
Write-Host ""

# ---------- ตัดสินใจลบ ----------
if ($targets.Count -eq 0) { Write-Host "No junk found." -ForegroundColor Green; return }

if ($Force) {
    Write-Host "FORCE mode: deleting..." -ForegroundColor Red
    foreach ($t in $targets) {
        try {
            if ($t.Kind -eq "File") { Remove-Item -LiteralPath $t.Path -Force }
            else { Remove-Item -LiteralPath $t.Path -Recurse -Force }
            Write-Host "  [DEL] $($t.Path)" -ForegroundColor DarkYellow
        } catch {
            Write-Host "  [ERR] $($t.Path) -> $($_.Exception.Message)" -ForegroundColor Red
        }
    }
    Write-Host "Done." -ForegroundColor Green
}
elseif ($Confirm) {
    Write-Host "CONFIRM mode: ask per item" -ForegroundColor Yellow
    foreach ($t in $targets) {
        $ans = Read-Host ("Delete [{0}] {1} ({2} MB)? (y/N)" -f $t.Kind, $t.Path, $t.SizeMB)
        if ($ans -eq "y" -or $ans -eq "Y") {
            try {
                if ($t.Kind -eq "File") { Remove-Item -LiteralPath $t.Path -Force }
                else { Remove-Item -LiteralPath $t.Path -Recurse -Force }
                Write-Host "  [DEL] $($t.Path)" -ForegroundColor DarkYellow
            } catch {
                Write-Host "  [ERR] $($t.Path) -> $($_.Exception.Message)" -ForegroundColor Red
            }
        } else { Write-Host "  [SKIP] $($t.Path)" -ForegroundColor DarkGray }
    }
}
else {
    Write-Host "DRY-RUN: not deleting (use -Confirm / -Force)" -ForegroundColor Cyan
    Write-Host "Logs: CSV + TXT in Root\logs" -ForegroundColor Cyan
}
