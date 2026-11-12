$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
python generate_icon.py
if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed' }
python -m PyInstaller --noconfirm --clean --onefile --windowed --name Fretwork --icon assets/fretwork.ico --add-data 'assets;assets' main.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
Copy-Item -LiteralPath 'THIRD_PARTY_NOTICES.md' -Destination 'dist/THIRD_PARTY_NOTICES.md' -Force
Copy-Item -LiteralPath 'licenses' -Destination 'dist' -Recurse -Force
Write-Host 'Ready: dist\Fretwork.exe'
