param(
    [string]$Python = ".\.venv\Scripts\python.exe",
    [string]$Compiler = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    [string]$OutputRoot = ""
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $OutputRoot) {
    $OutputRoot = Join-Path $repo ("dist\setup-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
}
$OutputRoot = [IO.Path]::GetFullPath($OutputRoot)
$Python = (Resolve-Path -LiteralPath $Python).Path
$Compiler = (Resolve-Path -LiteralPath $Compiler).Path
$package = Join-Path $OutputRoot "package"
& "$PSScriptRoot\build-windows.ps1" -Python $Python -OutputRoot $package -PortableDirectory
$version = & $Python -c "import sys;sys.path.insert(0,sys.argv[1]);from src import __version__;print(__version__)" $repo
if ($LASTEXITCODE -ne 0) { throw "Version lookup failed." }
& $Python "$PSScriptRoot\installer-art.py" $OutputRoot
if ($LASTEXITCODE -ne 0) { throw "Installer artwork generation failed." }
$payload = Join-Path $package "dist\Carpet Color"
& $Compiler "/DVersion=$version" "/DPayload=$payload" "/DArtwork=$OutputRoot" "/O$OutputRoot" "$PSScriptRoot\CarpetColor.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed." }
Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $OutputRoot "Carpet-Color-Setup-x64.exe")
