$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

py -3.15 -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }

py -3.15 -m PyInstaller --noconfirm --clean --onedir --windowed `
    --name TypingCat --icon assets\icons\icon.ico main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }

$appDirectory = Join-Path $PSScriptRoot 'dist\TypingCat'
$assetsDestination = Join-Path $appDirectory 'assets'
if (Test-Path -LiteralPath $assetsDestination) {
    Remove-Item -LiteralPath $assetsDestination -Recurse -Force
}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'assets') -Destination $assetsDestination -Recurse
Write-Host 'Built dist\TypingCat\TypingCat.exe with editable dist\TypingCat\assets folder.'
