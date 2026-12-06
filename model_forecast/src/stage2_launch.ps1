# Stage 2 unattended launcher (DEVIATIONS.md D12). Runs the four Stage 2 run scripts one after
# another and keeps Windows awake while they run. Run procedure only: no model, input, score or
# rule is changed by it.
#   - GAM, LightGBM and hhh4 each run whatever happened to the one before (HANDOFF A5 joined them
#     with &&, so one unexpected error would have skipped all later scripts); the ensembles run
#     last and stop by themselves if a member fold is missing.
#   - Every script skips finished folds, so after an interruption just start this again.
#   - Each script's console output (including any R error) goes to outputs/stage2/console_<name>.txt;
#     progress lines go to outputs/stage2/run_log.txt as before.
# Start it detached from the editor, from the project root:
#   powershell -NoProfile -ExecutionPolicy Bypass -File model_forecast\src\stage2_launch.ps1
$ErrorActionPreference = 'Continue'
$MF   = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$R    = Join-Path $env:LOCALAPPDATA 'Programs\R\R-4.6.2\bin\Rscript.exe'
$OUT  = Join-Path $MF 'outputs\stage2'
$LOG  = Join-Path $OUT 'run_log.txt'
New-Item -ItemType Directory -Force $OUT | Out-Null

function Write-Launch($msg) {
  $line = '[{0}] [launcher pid {1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $PID, $msg
  Add-Content -Path $LOG -Value $line -Encoding ascii
}

# Keep the system awake (not the display) while this process lives; Windows drops the request
# automatically when the process ends.
Add-Type -Namespace Win32 -Name Power -MemberDefinition @'
[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);
'@
$ES_CONTINUOUS = [uint32]'0x80000000'; $ES_SYSTEM_REQUIRED = [uint32]'0x00000001'
[void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS -bor $ES_SYSTEM_REQUIRED)

Set-Location $MF
Write-Launch "==== Stage 2 launcher started (R: $R)"
foreach ($name in 'gam', 'lgb', 'hhh4', 'ensembles') {
  $script  = "src\stage2_run_$name.R"
  $console = Join-Path $OUT "console_$name.txt"
  Write-Launch "starting $script"
  & cmd.exe /c "`"$R`" `"$script`" >> `"$console`" 2>&1"
  Write-Launch "$script exited with code $LASTEXITCODE"
}
Write-Launch '==== Stage 2 launcher finished'
[void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS)
