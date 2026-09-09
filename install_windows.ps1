# Install Monitor Brightness (xbrt) for Windows
# - copies the app to a stable folder
# - creates Start Menu + Desktop shortcuts for the GUI
# - adds the CLI (xbrt) to the user PATH
#
# Run: powershell -ExecutionPolicy Bypass -File install_windows.ps1

$ErrorActionPreference = "Stop"

$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\MonitorBrightness"

Write-Host "Installing Monitor Brightness ..." -ForegroundColor Cyan

New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null

$Files = @("xbrt_win.py", "brightness_gui.py", "brightness-gui.bat", "xbrt.cmd")
foreach ($f in $Files) {
    $src = Join-Path $SourceDir $f
    if (Test-Path $src) {
        Copy-Item -Path $src -Destination $InstallDir -Force
        Write-Host "  copied $f" -ForegroundColor Green
    } else {
        Write-Warning "  missing: $f"
    }
}

# ── Shortcuts ───────────────────────────────────────────────
$WshShell = New-Object -ComObject WScript.Shell

function New-Shortcut {
    param($LinkPath, $Target, $Arguments, $Icon)
    $Link = $WshShell.CreateShortcut($LinkPath)
    $Link.TargetPath = $Target
    if ($Arguments) { $Link.Arguments = $Arguments }
    if ($Icon) { $Link.IconLocation = $Icon }
    $Link.Save()
}

$GuiBat = Join-Path $InstallDir "brightness-gui.bat"
New-Shortcut `
    -LinkPath (Join-Path ([Environment]::GetFolderPath("Desktop")) "Monitor Brightness.lnk") `
    -Target $GuiBat
Write-Host "  desktop shortcut created" -ForegroundColor Green

$StartMenu = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
New-Shortcut `
    -LinkPath (Join-Path $StartMenu "Monitor Brightness.lnk") `
    -Target $GuiBat
Write-Host "  start menu shortcut created" -ForegroundColor Green

# ── PATH ────────────────────────────────────────────────────
$Reg = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment", $true)
$OldPath = $Reg.GetValue("Path", "", [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
$Parts = @($OldPath -split ";") | Where-Object { $_ -and $_ -ne $InstallDir }
$NewPath = (@($Parts) + $InstallDir) -join ";"
if ($NewPath -ne $OldPath) {
    $Reg.SetValue("Path", $NewPath, [Microsoft.Win32.RegistryValueKind]::ExpandString)
    Write-Host "  added to PATH (open a NEW terminal to use 'xbrt')" -ForegroundColor Green
} else {
    Write-Host "  already in PATH" -ForegroundColor Green
}

Write-Host ""
Write-Host "Done!" -ForegroundColor Cyan
Write-Host "  - GUI:          'Monitor Brightness' on your Desktop/Start Menu"
Write-Host "  - CLI:          xbrt status / xbrt set 70 / xbrt night warm"
Write-Host "  - Config lives: $env:APPDATA\xbrt"
Write-Host "  - To uninstall: delete $InstallDir and the shortcuts."