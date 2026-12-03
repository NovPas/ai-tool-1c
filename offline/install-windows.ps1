param(
    [string]$Destination = (Join-Path $PSScriptRoot "runtime"),
    [switch]$InstallKilo
)

$ErrorActionPreference = "Stop"

New-Item -ItemType Directory -Force -Path $Destination | Out-Null

function Resolve-OfflineArchive {
    param([string]$RelativePath, [string]$ExpectedSha256)
    $source = Join-Path $PSScriptRoot $RelativePath
    if (-not (Test-Path $source)) {
        $parts = @(Get-ChildItem "$source.part-*" | Sort-Object Name)
        if ($parts.Count -eq 0) { throw "Archive and its parts are missing: $source" }
        $archiveDir = Join-Path $Destination "archives"
        New-Item -ItemType Directory -Force -Path $archiveDir | Out-Null
        $assembled = Join-Path $archiveDir ([IO.Path]::GetFileName($source))
        $output = [IO.File]::Open($assembled, [IO.FileMode]::Create, [IO.FileAccess]::Write)
        try {
            foreach ($part in $parts) {
                $input = [IO.File]::OpenRead($part.FullName)
                try { $input.CopyTo($output) } finally { $input.Dispose() }
            }
        } finally { $output.Dispose() }
        $source = $assembled
    }
    $actual = (Get-FileHash -Algorithm SHA256 $source).Hash.ToLowerInvariant()
    if ($actual -ne $ExpectedSha256) { throw "SHA-256 mismatch: $source" }
    return $source
}

$pythonArchive = Resolve-OfflineArchive "python\cpython-3.13.18+20261201-windows-x64.tar.gz" "f8d22ea1ca7274e0f48910911c0082b5b0562b1dd254d1aafa56887a2b4eee10"
$nodeArchive = Resolve-OfflineArchive "node\node-v24.23.0-win-x64.zip" "7f8cb5585b380e593928948c25f94dedea987f5f5a8d51fbbf3b2a1511cc8772"
$bslArchive = Resolve-OfflineArchive "vscode\bsl-language-server-win-1.0.7.zip" "fed523e3b6d1d64c65a0df08ff74088c4d26eb3c550a2ff776c84ac2c8655c30"
$kiloVsix = Resolve-OfflineArchive "vscode\kilo-vscode-win32-x64-7.8.40.vsix" "e777ef234999ad5228c0b054dec168ff00848807dbe6375f922c0b172951ca85"
$chromiumArchive = Resolve-OfflineArchive "playwright\chromium-145.0.7632.6-win64.zip" "08476e6fe550ccbc0d11d1ab030292fc4e32d4987400c77b2d1905a6bd13b4f6"
$headlessArchive = Resolve-OfflineArchive "playwright\chromium-headless-shell-145.0.7632.6-win64.zip" "839500db9e1b0865961ce8b05134ba3d3d71b82be5dec236d6c87ecd93e082cd"
$ffmpegArchive = Resolve-OfflineArchive "playwright\ffmpeg-1011-win64.zip" "8d08827c019ad36e7b9d49d3648447d884534cb2acf200e71c715f6dd834cc50"
$browserRoot = Join-Path $Destination "ms-playwright"

tar.exe -xzf $pythonArchive -C $Destination
Expand-Archive -Path $nodeArchive -DestinationPath $Destination -Force
Expand-Archive -Path $bslArchive -DestinationPath $Destination -Force
New-Item -ItemType Directory -Force -Path $browserRoot | Out-Null
$chromium = Join-Path $browserRoot "chromium-1208"
$headless = Join-Path $browserRoot "chromium_headless_shell-1208"
$ffmpeg = Join-Path $browserRoot "ffmpeg-1011"
New-Item -ItemType Directory -Force -Path $chromium, $headless, $ffmpeg | Out-Null
Expand-Archive -Path $chromiumArchive -DestinationPath $chromium -Force
Expand-Archive -Path $headlessArchive -DestinationPath $headless -Force
Expand-Archive -Path $ffmpegArchive -DestinationPath $ffmpeg -Force
New-Item -ItemType File -Force -Path (Join-Path $chromium "INSTALLATION_COMPLETE"), `
    (Join-Path $headless "INSTALLATION_COMPLETE"), (Join-Path $ffmpeg "INSTALLATION_COMPLETE") | Out-Null

$python = Join-Path $Destination "python\python.exe"
& $python -m pip install --no-index --find-links (Join-Path $PSScriptRoot "wheelhouse") `
    -r (Join-Path $PSScriptRoot "..\vendor\cc-1c-skills-py\requirements.txt")

if ($InstallKilo) {
    $code = Get-Command code -ErrorAction Stop
    & $code.Source --install-extension $kiloVsix --force
}

Write-Host "Python: $python"
Write-Host "Node: $(Join-Path $Destination 'node-v24.23.0-win-x64\node.exe')"
Write-Host "BSL LS: $(Join-Path $Destination 'bsl-language-server\bsl-language-server.exe')"
Write-Host "Kilo VSIX: $kiloVsix"
Write-Host "Playwright browsers: $browserRoot"
