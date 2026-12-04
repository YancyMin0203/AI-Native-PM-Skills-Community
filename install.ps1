[CmdletBinding(SupportsShouldProcess=$true)]
param([Parameter(Mandatory=$true)][string]$ProjectRoot)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath $ProjectRoot).Path
if (-not (Test-Path -LiteralPath $project -PathType Container)) { throw 'ProjectRoot must be an existing directory.' }
$source = Join-Path $PSScriptRoot '.agents\skills'
$dest = Join-Path $project '.agents\skills'
$skills = @(Get-ChildItem -LiteralPath $source -Directory -Force)
$expected = @('design-system','figma-collaboration','html-first-design','pixel-perfect','pm-workflow','product-acceptance','product-analysis','production-delivery','visual-design')
if (@(Compare-Object ($skills.Name | Sort-Object) ($expected | Sort-Object)).Count -ne 0) { throw 'Expected exactly the nine community skills.' }
foreach ($part in @((Join-Path $project '.agents'), $dest)) {
    if (Test-Path -LiteralPath $part) {
        $item = Get-Item -LiteralPath $part -Force
        if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Destination must be ordinary directories inside the project.' }
    }
}
if (@(Get-ChildItem -LiteralPath $source -Recurse -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint }).Count -gt 0) { throw 'Linked source paths are not supported.' }
foreach ($skill in $skills) {
    if (-not (Test-Path -LiteralPath (Join-Path $skill.FullName 'SKILL.md') -PathType Leaf)) { throw "Invalid skill: $($skill.Name)" }
    if (Test-Path -LiteralPath (Join-Path $dest $skill.Name)) { throw "Conflict: $($skill.Name). Nothing copied. Back up and resolve manually." }
}
if ($PSCmdlet.ShouldProcess($dest, "Copy $($skills.Count) PM skills; no overwrite")) {
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    foreach ($skill in $skills) {
        Copy-Item -LiteralPath $skill.FullName -Destination (Join-Path $dest $skill.Name) -Recurse -ErrorAction Stop
    }
    Write-Host 'Copied. Start a new Codex session and verify skill discovery.'
}
