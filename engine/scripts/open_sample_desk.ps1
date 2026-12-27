param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$engine = Split-Path -Parent $PSScriptRoot
$distro = 'Ubuntu'
if ($engine -match '^\\\\(?:wsl\.localhost|wsl\$)\\([^\\]+)\\(.+)$') {
    $distro = $Matches[1]
    $linuxEngine = '/' + $Matches[2].Replace('\', '/')
} else {
    $linuxEngine = (& wsl.exe -d $distro --exec wslpath -a $engine)
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the studio engine in WSL.' }
}
$url = 'http://127.0.0.1:8000/api/extractor'
function Test-SampleDesk {
    try {
        $page = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        return $page.Content.Contains('<title>Sample desk')
    } catch { return $false }
}
if (-not (Test-SampleDesk)) {
    Write-Host "Starting Sample desk in WSL ($distro, $linuxEngine)"
    $log = Join-Path ([System.IO.Path]::GetTempPath()) 'sample-desk-engine.log'
    $engineArgument = if ($linuxEngine -match '\s') { '"' + $linuxEngine + '"' } else { $linuxEngine }
    $server = Start-Process -FilePath 'wsl.exe' -WindowStyle Hidden -PassThru -RedirectStandardError $log -ArgumentList @(
        '-d', $distro, '--cd', $engineArgument,
        '--exec', '.venv/bin/studio', 'serve', '--host', '127.0.0.1', '--port', '8000'
    )
    $deadline = (Get-Date).AddSeconds(45)
    while (-not (Test-SampleDesk)) {
        if ($server.HasExited -or (Get-Date) -gt $deadline) {
            throw "Sample desk could not start. Check $log for details."
        }
        Start-Sleep -Milliseconds 400
    }
}
if (-not $NoBrowser) { Start-Process $url }
