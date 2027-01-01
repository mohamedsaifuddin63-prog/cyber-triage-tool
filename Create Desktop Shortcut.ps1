$ErrorActionPreference = 'Stop'
$projectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path $projectDir '.venv\Scripts\pythonw.exe'
$appPath = Join-Path $projectDir 'app.py'
$iconPath = Join-Path $projectDir 'assets\forensara.ico'
$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop 'Forensara Cyber Triage.lnk'
$shell = New-Object -ComObject WScript.Shell

try {
    if (-not (Test-Path $pythonw)) { throw 'The app Python environment was not created. Run the installer again.' }
    if (-not (Test-Path $appPath)) { throw 'app.py was not found. Keep this installer inside the extracted project folder.' }
    if (-not (Test-Path $iconPath)) { throw 'The Forensara app icon is missing from the project folder.' }

    $shortcut = $shell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = $pythonw
    $shortcut.Arguments = '"' + $appPath + '"'
    $shortcut.WorkingDirectory = $projectDir
    $shortcut.IconLocation = $iconPath + ',0'
    $shortcut.Description = 'Open the Forensara Cyber Triage desktop prototype'
    $shortcut.WindowStyle = 1
    $shortcut.Save()

    [void]$shell.Popup('Desktop shortcut created. Open “Forensara Cyber Triage” from your Desktop to launch the app.', 0, 'Forensara shortcut ready', 64)
    exit 0
}
catch {
    [void]$shell.Popup($_.Exception.Message, 0, 'Could not create shortcut', 48)
    exit 1
}
