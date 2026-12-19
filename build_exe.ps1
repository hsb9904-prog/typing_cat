$ErrorActionPreference = 'Stop'

py -3.15 -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }

$assets = @(
    'head.png',
    'eyes.png',
    'keyboard_hand.png',
    'mouse_hand.png',
    'table.png',
    'keyboard.png',
    'mouse.png',
    'tray_icon.png'
)

$arguments = @(
    '-3.15', '-m', 'PyInstaller',
    '--noconfirm', '--clean', '--onefile', '--windowed',
    '--name', 'TypingCat',
    '--icon', 'icon.ico'
)
foreach ($asset in $assets) {
    $arguments += @('--add-data', "$asset;.")
}
$arguments += 'main.py'
py @arguments
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }
Write-Host 'Built dist\TypingCat.exe'
