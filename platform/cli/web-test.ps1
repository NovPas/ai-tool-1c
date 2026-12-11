param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$WebTestArguments
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$node = Join-Path $root "offline\runtime\node-v24.23.0-win-x64\node.exe"
$runner = Join-Path $root "vendor\cc-1c-skills-py\.claude\skills\web-test\scripts\run.mjs"
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $root "offline\runtime\ms-playwright"
& $node $runner @WebTestArguments
exit $LASTEXITCODE
