param([string]$Root = 'D:\48\481\New Papers\BDA_To_HHO_paper', [int]$Workers = 4, [switch]$InstallDependencies, [switch]$PilotOnly)
$ErrorActionPreference = 'Stop'
$Code = Join-Path $Root 'Revision\Code'
Set-Location -LiteralPath $Code
$Python = 'python'
if ($InstallDependencies) {
    & $Python -m pip install 'pymoo==0.6.1.5'
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
}
& $Python -c 'import pymoo,numpy,pandas,scipy,PIL; print(pymoo.__version__)'
if ($LASTEXITCODE -ne 0) { throw 'Missing dependencies. Rerun with -InstallDependencies if authorized.' }
$Stages = @('pilot','calibration','e7','reference','analysis')
if ($PilotOnly) { $Stages = @('pilot') }
foreach ($Stage in $Stages) {
    Write-Host "Starting $Stage"
    & $Python -u (Join-Path $Code 'E7_E8_Run.py') $Stage --root $Root --workers $Workers
    if ($LASTEXITCODE -ne 0) { throw "Stage $Stage failed. Existing completed records retained." }
}
