$ErrorActionPreference = "Stop"
Write-Host "=== CADCraft repository inspection ===" -ForegroundColor Cyan
if (-not (Test-Path ".\Cargo.toml")) {
  Write-Error "Run this script from the root of a cloned CADCraft repository."
}
Write-Host "`nGit status:"
git status --short
Write-Host "`nTop-level entries:"
Get-ChildItem -Force | Select-Object Mode, Name
Write-Host "`nWorkspace metadata (Cargo):"
cargo metadata --no-deps --format-version 1 | Out-File -Encoding utf8 ".\cadcraft-workspace-metadata.json"
Write-Host "Saved cadcraft-workspace-metadata.json"
Write-Host "`nKey upstream integration docs:"
@("docs\control-protocol.md", "docs\cli.md", "README.md", "AGENTS.md") | ForEach-Object {
  "{0}: {1}" -f $_, (Test-Path $_)
}
Write-Host "`nNo source files were modified by this inspection."
