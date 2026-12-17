# Removes the Cooked startup shortcut (does not delete your data).
$link = Join-Path ([Environment]::GetFolderPath("Startup")) "Cooked.lnk"
if (Test-Path $link) { Remove-Item $link; Write-Host "Autostart removed." } else { Write-Host "Autostart was not enabled." }
