param(
    [string]$Python = "python",
    [ValidatePattern('^\d+\.\d+\.\d+$')][string]$Version
)

# ASCII for Windows PowerShell 5.1. Never clear or replace an earlier release.
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $sourceVersion = & $Python -c "from bt import __version__; print(__version__)"
    if ($LASTEXITCODE -ne 0 -or $sourceVersion -notmatch '^\d+\.\d+\.\d+$') { throw 'Cannot determine Booktify version.' }
    if (-not $Version) { $Version = $sourceVersion }
    if ($Version -ne $sourceVersion) { throw "Requested $Version, source is $sourceVersion." }
    $release = Join-Path $PSScriptRoot "release\v$Version"
    if (Test-Path -LiteralPath $release) { throw "Release directory already exists: $release" }
    & $Python -c "import sys, struct, PyInstaller, PySide6, lxml, pypdf, PIL; assert sys.platform == 'win32' and struct.calcsize('P') == 8, 'Windows x64 required'"
    if ($LASTEXITCODE -ne 0) { throw 'Missing Windows x64 build environment.' }
    & $Python -m PyInstaller --noconfirm --clean --distpath dist-next --workpath build-next booktify.spec
    if ($LASTEXITCODE -ne 0) { throw 'Application build failed.' }
    & $Python -m PyInstaller --noconfirm --clean --distpath dist-setup --workpath build-setup booktify-installer.spec
    if ($LASTEXITCODE -ne 0) { throw 'Installer build failed.' }
    New-Item -ItemType Directory -Force (Join-Path $PSScriptRoot 'release') | Out-Null
    $stage = New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot ("release\.stage-$Version-" + [guid]::NewGuid()))
    $portable = Join-Path $stage.FullName "Booktify-$Version-portable-win64.zip"
    $setup = Join-Path $stage.FullName "Booktify-$Version-setup.exe"
    Compress-Archive -Path 'dist-next\Booktify\Booktify.exe','dist-next\Booktify\_internal' -DestinationPath $portable
    Copy-Item 'dist-setup\BooktifySetup.exe' $setup
    Get-FileHash $portable,$setup -Algorithm SHA256 | ForEach-Object {
        "$($_.Hash.ToLowerInvariant())  $(Split-Path $_.Path -Leaf)"
    } | Set-Content -Encoding ASCII (Join-Path $stage.FullName 'SHA256SUMS.txt')
    [IO.Directory]::Move($stage.FullName, $release)
    Get-ChildItem -LiteralPath $release
} finally {
    Pop-Location
}
