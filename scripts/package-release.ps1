param([Parameter(Mandatory)][string]$OutputRoot)
$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath $OutputRoot).Path
$portable = Join-Path $root "package\dist\Carpet Color"
$installer = Join-Path $root "Carpet-Color-Setup-x64.exe"
$archive = Join-Path $root "Carpet-Color-Portable-x64.zip"
if (Test-Path $archive) { throw "Use a fresh output directory." }
if (!(Test-Path $installer) -or !(Test-Path (Join-Path $portable "Carpet Color.exe"))) {
    throw "Missing installer or portable binary."
}
$files = Get-ChildItem -File -Recurse -LiteralPath $portable
if ($files | Where-Object { $_.Name -match '(^\.env|\.log$|\.pfx$|\.pem$|\.key$|\.lnk$|\.sqlite|state\.json$)' }) {
    throw "Unexpected private or local data in the package."
}
[IO.Compression.ZipFile]::CreateFromDirectory($portable, $archive, [IO.Compression.CompressionLevel]::Optimal, $true)
$lines = foreach ($path in @($installer, $archive)) {
    $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $([IO.Path]::GetFileName($path))"
}
$lines | Set-Content -Encoding ascii -LiteralPath (Join-Path $root "SHA256SUMS")
