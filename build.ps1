$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$buildPython = if (Test-Path -LiteralPath '.venv-build/Scripts/python.exe') { Join-Path $PSScriptRoot '.venv-build/Scripts/python.exe' } else { 'python' }
& $buildPython -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
& $buildPython generate_icon.py
if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed' }
& $buildPython -m PyInstaller --noconfirm --clean --onedir --contents-directory _internal --distpath build/release --workpath build/onedir --windowed --name Fretwork --icon assets/fretwork.ico --add-data 'assets;assets' main.py
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
$stagedExecutable = Join-Path $PSScriptRoot 'build/release/Fretwork/Fretwork.exe'
$installedExecutable = Join-Path $PSScriptRoot 'dist/Fretwork.exe'
$previousQtPlatform = $env:QT_QPA_PLATFORM
$env:QT_QPA_PLATFORM = 'offscreen'
try {
    foreach ($check in @('--smoke-test', '--song-viewer-smoke-test')) {
        $checkProcess = Start-Process -FilePath $stagedExecutable -ArgumentList $check -PassThru -WindowStyle Hidden
        if (-not $checkProcess.WaitForExit(60000)) {
            Stop-Process -Id $checkProcess.Id -Force
            throw "Executable check timed out: $check"
        }
        if ($checkProcess.ExitCode -ne 0) { throw "Executable check failed: $check" }
    }
} finally {
    $env:QT_QPA_PLATFORM = $previousQtPlatform
}
$runningCopies = Get-Process Fretwork -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $installedExecutable }
foreach ($runningCopy in $runningCopies) { $null = $runningCopy.CloseMainWindow() }
foreach ($runningCopy in $runningCopies) {
    if (-not $runningCopy.WaitForExit(3000)) { Stop-Process -Id $runningCopy.Id -Force }
}
New-Item -ItemType Directory -Path 'dist' -Force | Out-Null
Copy-Item -LiteralPath 'build/release/Fretwork/_internal' -Destination 'dist' -Recurse -Force
Copy-Item -LiteralPath $stagedExecutable -Destination $installedExecutable -Force
Copy-Item -LiteralPath 'THIRD_PARTY_NOTICES.md' -Destination 'dist/THIRD_PARTY_NOTICES.md' -Force
Copy-Item -LiteralPath 'licenses' -Destination 'dist' -Recurse -Force
Write-Host 'Ready: dist\Fretwork.exe'
