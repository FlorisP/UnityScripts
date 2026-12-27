param([string]$Go='go')
$ErrorActionPreference='Stop'
$runtime=Join-Path $env:LOCALAPPDATA 'RemoteLive'
python -m venv "$runtime/env"
if($LASTEXITCODE){throw 'Python environment failed'}
& "$runtime/env/Scripts/python.exe" -m pip install --only-binary=:all: aiortc==1.18.0 aiohttp==3.14.5 av==19.1.0
if($LASTEXITCODE){throw 'Python packages failed'}
& $Go build -C "$PSScriptRoot/tail" -trimpath -o "$runtime/RemoteLive.exe" .
if($LASTEXITCODE){throw 'Go build failed'}
