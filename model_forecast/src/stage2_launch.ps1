# Stage 2 unattended launcher (DEVIATIONS.md D12). Runs the four Stage 2 run scripts one after
# another and keeps Windows awake while they run. Run procedure only: no model, input, score or
# rule is changed by it.
#   - GAM, LightGBM and hhh4 each run whatever happened to the one before (HANDOFF A5 joined them
#     with &&, so one unexpected error would have skipped all later scripts); the ensembles run
#     last and stop by themselves if a member fold is missing.
#   - Each R script runs in its own hidden console, and this launcher ignores Ctrl+C, so a
#     console signal sent elsewhere cannot stop the run (the first launch was stopped that way
#     after 4 folds, D12).
#   - A script that exits with an error is started again (it resumes from its finished folds),
#     until it exits cleanly or 3 attempts in a row add no new fold.
#   - Each script's console output (including any R error) goes to outputs/stage2/console_<name>.txt;
#     progress lines go to outputs/stage2/run_log.txt as before.
# Start it detached from the editor, from the project root:
#   powershell -NoProfile -ExecutionPolicy Bypass -File model_forecast\src\stage2_launch.ps1
$ErrorActionPreference = 'Continue'
try { [Console]::TreatControlCAsInput = $true } catch { }
$MF   = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$R    = Join-Path $env:LOCALAPPDATA 'Programs\R\R-4.6.2\bin\Rscript.exe'
$OUT  = Join-Path $MF 'outputs\stage2'
$LOG  = Join-Path $OUT 'run_log.txt'
$MAX_FRUITLESS = 3
New-Item -ItemType Directory -Force $OUT | Out-Null

function Write-Launch($msg) {
  $line = '[{0}] [launcher pid {1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $PID, $msg
  Add-Content -Path $LOG -Value $line -Encoding ascii
}
function Get-DoneCount { @(Get-ChildItem (Join-Path $OUT 'folds') -Recurse -Filter '*_fit.csv' -ErrorAction SilentlyContinue).Count }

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
  $fruitless = 0; $attempt = 0
  while ($true) {
    $attempt++
    $before = Get-DoneCount
    Write-Launch "starting $script (attempt $attempt)"
    $p = Start-Process -FilePath 'cmd.exe' -WorkingDirectory $MF -WindowStyle Hidden -PassThru -Wait `
           -ArgumentList "/c `"`"$R`" `"$script`" >> `"$console`" 2>&1`""
    $code = $p.ExitCode
    Write-Launch "$script exited with code $code"
    if ($code -eq 0) { break }
    if ((Get-DoneCount) -gt $before) { $fruitless = 0 } else { $fruitless++ }
    if ($fruitless -ge $MAX_FRUITLESS) {
      Write-Launch "$script failed $MAX_FRUITLESS times in a row without finishing a fold; moving on"
      break
    }
  }
}
Write-Launch '==== Stage 2 launcher finished'
[void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS)
