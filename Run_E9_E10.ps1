param([int]$Workers=4,[switch]$PilotOnly,[string]$Root='D:\48\481\New Papers\BDA_To_HHO_paper')
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
function Run($Script,[switch]$Pilot) {
 $a=@($Script,'--root',$Root,'--workers',"$Workers")
 if($Pilot){$a+='--pilot'}
 Write-Host "[$(Get-Date -Format HH:mm:ss)] Starting $Script" -ForegroundColor Cyan
 & python -u @a
 if($LASTEXITCODE -ne 0){throw "Failed: $Script. Completed checkpoints retained."}
}
Run 'E9_E10_00_Preflight.py'
Run 'E9_01_Dataset_Validation.py'
Run 'E10_01_Recover_Shares.py'
foreach($s in @('E9_02_Run_Optimization.py','E9_03_Common_Evaluation.py','E9_04_Robustness.py','E10_02_Randomness_Tests.py')){Run $s -Pilot}
if($PilotOnly){return}
foreach($s in @('E9_02_Run_Optimization.py','E9_03_Common_Evaluation.py','E9_04_Robustness.py','E10_02_Randomness_Tests.py','E9_E10_03_Final_Analysis.py')){Run $s}
