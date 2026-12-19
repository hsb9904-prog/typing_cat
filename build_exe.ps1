$ErrorActionPreference = 'Stop'

py -3.15 -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }

$arguments = @(
    '-3.15', '-m', 'PyInstaller',
    '--noconfirm', '--clean', '--onefile', '--windowed',
    '--name', 'TypingCat',
    '--icon', 'assets\icons\icon.ico'
)

$modelDirs = Get-ChildItem (Join-Path $PSScriptRoot 'assets') -Directory -Filter 'model_*'
foreach ($modelDir in $modelDirs) {
    foreach ($file in Get-ChildItem $modelDir.FullName -File | Where-Object { $_.Extension -in '.png', '.json' }) {
        $relativePath = $file.FullName.Substring($PSScriptRoot.Length + 1)
        $destination = Split-Path $relativePath -Parent
        $arguments += @('--add-data', "$relativePath;$destination")
    }
}
$arguments += @('--add-data', 'assets\icons\model_01_tray.png;assets\icons')
$arguments += 'main.py'
py @arguments
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }
Write-Host 'Built dist\TypingCat.exe'

