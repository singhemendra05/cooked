# OPT-IN: start Cooked (tracker + dashboard, no console window, no browser) at Windows login.
# Run:  powershell -ExecutionPolicy Bypass -File scripts\enable_autostart.ps1
$root = Split-Path -Parent $PSScriptRoot
$python = (Get-Command python -ErrorAction Stop).Source
$pythonw = Join-Path (Split-Path $python) "pythonw.exe"
if (-not (Test-Path $pythonw)) { Write-Error "pythonw.exe not found next to python.exe"; exit 1 }
$startup = [Environment]::GetFolderPath("Startup")
$link = Join-Path $startup "Cooked.lnk"
$shell = New-Object -ComObject WScript.Shell
$sc = $shell.CreateShortcut($link)
$sc.TargetPath = $pythonw
$sc.Arguments = "`"$root\cooked.py`" --no-browser"
$sc.WorkingDirectory = $root
$sc.Save()
Write-Host "Cooked will now start with Windows. Shortcut: $link"
