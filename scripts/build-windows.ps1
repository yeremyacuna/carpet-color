param(
    [string]$Python = "python",
    [string]$OutputRoot = "",
    [long]$SourceDateEpoch = 0,
    [switch]$PortableDirectory
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
if (-not $OutputRoot) {
    $OutputRoot = Join-Path $repo ("dist\build-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
}
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
if (Test-Path -LiteralPath $OutputRoot) {
    throw "Choose a new build output directory. This script does not overwrite previous builds."
}
if (-not $SourceDateEpoch) {
    $SourceDateEpoch = [long](git -C $repo log -1 --format=%ct)
    if ($LASTEXITCODE -ne 0 -or -not $SourceDateEpoch) {
        throw "Pass -SourceDateEpoch if the source does not have a Git checkout."
    }
}

$previousDate = $env:SOURCE_DATE_EPOCH
$previousHashSeed = $env:PYTHONHASHSEED
$env:SOURCE_DATE_EPOCH = [string]$SourceDateEpoch
$env:PYTHONHASHSEED = "0"
New-Item -ItemType Directory -Path $OutputRoot | Out-Null
Push-Location -LiteralPath $repo
try {
    $brandIcon = Join-Path $repo "assets\icons\carpet-color.ico"
    $brandSymbol = Join-Path $repo "assets\logos\carpet-color-symbol.png"
    $entryPoint = Join-Path $repo "src\main.py"
    $notices = Join-Path $OutputRoot "THIRD_PARTY.txt"
    & $Python "$PSScriptRoot\third-party.py" $notices
    if ($LASTEXITCODE -ne 0) { throw "Third-party notices could not be collected." }
    $layout = if ($PortableDirectory) { "--onedir" } else { "--onefile" }
    $buildArgs = @(
        "-m", "PyInstaller", $layout, "--windowed", "--noupx",
        "--name", "Carpet Color", "--paths", $repo,
        "--collect-data", "customtkinter",
        "--icon", $brandIcon,
        "--add-data", "${repo}\LICENSE:.",
        "--add-data", "${notices}:.",
        "--add-data", "${repo}\assets\icons:assets\icons",
        "--add-data", "${brandSymbol}:assets\logos",
        "--add-data", "${repo}\assets\symbols:assets\symbols",
        "--specpath", $OutputRoot,
        "--workpath", (Join-Path $OutputRoot "build"),
        "--distpath", (Join-Path $OutputRoot "dist"),
        $entryPoint
    )
    & $Python @buildArgs
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller exited with code $LASTEXITCODE."
    }
    $executable = if ($PortableDirectory) { "dist\Carpet Color\Carpet Color.exe" } else { "dist\Carpet Color.exe" }
    Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $OutputRoot $executable)
} finally {
    Pop-Location
    $env:SOURCE_DATE_EPOCH = $previousDate
    $env:PYTHONHASHSEED = $previousHashSeed
}
