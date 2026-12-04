[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$testBase = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$testRoot = Join-Path $testBase ('pm-community-install-' + [Guid]::NewGuid().ToString('N'))
if (-not $testRoot.StartsWith($testBase, [StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid test directory.' }
New-Item -ItemType Directory -Path $testRoot | Out-Null
try {
    & (Join-Path $repo 'install.ps1') -ProjectRoot $testRoot -WhatIf
    if (Test-Path -LiteralPath (Join-Path $testRoot '.agents')) { throw 'WhatIf wrote files.' }
    Write-Host 'PASS preview writes nothing'
    & (Join-Path $repo 'install.ps1') -ProjectRoot $testRoot
    $installed = Join-Path $testRoot '.agents/skills'
    $skills = @(Get-ChildItem -LiteralPath $installed -Directory -Force)
    if ($skills.Count -ne 9) { throw 'Incorrect skill count.' }
    $sourceRoot = Join-Path $repo '.agents/skills'
    $originalFiles = @(Get-ChildItem -LiteralPath $sourceRoot -Recurse -File -Force | Where-Object { $_.FullName -notmatch '[\\/]__pycache__[\\/]' })
    foreach ($file in $originalFiles) {
        $relative = $file.FullName.Substring($sourceRoot.Length).TrimStart('\','/')
        $target = Join-Path $installed $relative
        if ((Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash -LiteralPath $target).Hash) { throw "Copy mismatch: $relative" }
    }
    Write-Host 'PASS nine skills and file hashes'
    $sentinel = Join-Path $installed 'pm-workflow/SKILL.md'
    [IO.File]::AppendAllText($sentinel, "`nlocal-sentinel`n")
    $before = (Get-FileHash -LiteralPath $sentinel).Hash
    $conflict = $false
    try { & (Join-Path $repo 'install.ps1') -ProjectRoot $testRoot } catch { $conflict = $true }
    if (-not $conflict -or (Get-FileHash -LiteralPath $sentinel).Hash -ne $before) { throw 'Conflict overwrote local data.' }
    Write-Host 'PASS conflict preserves local changes'
    $partial = Join-Path $testRoot 'partial'
    New-Item -ItemType Directory -Path (Join-Path $partial '.agents/skills/visual-design') -Force | Out-Null
    $blocked = $false
    try { & (Join-Path $repo 'install.ps1') -ProjectRoot $partial } catch { $blocked = $true }
    if (-not $blocked -or @(Get-ChildItem -LiteralPath (Join-Path $partial '.agents/skills') -Force).Count -ne 1) { throw 'Preflight allowed partial installation.' }
    Write-Host 'PASS late-name conflict prevents partial copy'
} finally {
    $resolved = [IO.Path]::GetFullPath($testRoot)
    if (-not $resolved.StartsWith($testBase, [StringComparison]::OrdinalIgnoreCase) -or (Split-Path -Leaf $resolved) -notlike 'pm-community-install-*') { throw 'Refusing unsafe cleanup.' }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
