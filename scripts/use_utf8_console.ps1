# Enable a UTF-8 PowerShell console for this session.
#
# Usage from the project root:
#   . .\scripts\use_utf8_console.ps1
#
# Dot-sourcing is intentional: it keeps $OutputEncoding changed in the
# current PowerShell session, so Chinese project files render correctly.

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[Console]::InputEncoding = $utf8NoBom
[Console]::OutputEncoding = $utf8NoBom
$OutputEncoding = $utf8NoBom

try {
    chcp 65001 | Out-Null
} catch {
    Write-Warning "Unable to switch code page to 65001. PowerShell output encoding was still set to UTF-8."
}

Write-Host "UTF-8 console enabled for this PowerShell session."

