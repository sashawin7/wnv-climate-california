# Stage 2 unattended launcher, second part (DEVIATIONS.md D14). Same procedure as
# stage2_launch.ps1 (D12): own hidden console per step, Ctrl+C ignored, Windows kept awake,
# console output in outputs/stage2/console_<name>.txt, progress in outputs/stage2/run_log.txt.
# Steps, in order, each whatever happened to the one before:
#   1. hhh4 (H, H+W): reruns the h = 2, 4 folds as direct h-week fits (resumes; retried as D12)
#   2. ensembles (E, E3) (resumes; retried as D12)
#   3. summary (src/stage2_summarize.py): stops by itself, writing a short REPORT.md, if any
#      fold failed or is missing
#   4. C8 diagnostic (src/stage2_diag_c8.R), report only
# Start it detached from the editor, from the project root:
#   powershell -NoProfile -ExecutionPolicy Bypass -File model_forecast\src\stage2_launch_d14.ps1
$ErrorActionPreference = 'Continue'
try { [Console]::TreatControlCAsInput = $true } catch { }
$MF   = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$R    = Join-Path $env:LOCALAPPDATA 'Programs\R\R-4.6.2\bin\Rscript.exe'
$PY   = Join-Path (Split-Path -Parent $MF) '.venv\Scripts\python.exe'
$OUT  = Join-Path $MF 'outputs\stage2'
$LOG  = Join-Path $OUT 'run_log.txt'
$MAX_FRUITLESS = 3

function Write-Launch($msg) {
  $line = '[{0}] [launcher pid {1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $PID, $msg
  Add-Content -Path $LOG -Value $line -Encoding ascii
}
function Get-DoneCount { @(Get-ChildItem (Join-Path $OUT 'folds') -Recurse -Filter '*_fit.csv' -ErrorAction SilentlyContinue).Count }

Add-Type -Namespace Win32 -Name Power -MemberDefinition @'
[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);
'@
$ES_CONTINUOUS = [uint32]'0x80000000'; $ES_SYSTEM_REQUIRED = [uint32]'0x00000001'
[void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS -bor $ES_SYSTEM_REQUIRED)

$steps = @(
  @{ name = 'hhh4';      exe = $R;  script = 'src\stage2_run_hhh4.R';      retry = $true  },
  @{ name = 'ensembles'; exe = $R;  script = 'src\stage2_run_ensembles.R'; retry = $true  },
  @{ name = 'summary';   exe = $PY; script = 'src\stage2_summarize.py';    retry = $false },
  @{ name = 'diag_c8';   exe = $R;  script = 'src\stage2_diag_c8.R';       retry = $false }
)
Set-Location $MF
Write-Launch "==== Stage 2 launcher (D14) started"
foreach ($s in $steps) {
  $console = Join-Path $OUT ("console_{0}.txt" -f $s.name)
  $fruitless = 0; $attempt = 0
  while ($true) {
    $attempt++
    $before = Get-DoneCount
    Write-Launch ("starting {0} (attempt {1})" -f $s.script, $attempt)
    $p = Start-Process -FilePath 'cmd.exe' -WorkingDirectory $MF -WindowStyle Hidden -PassThru -Wait `
           -ArgumentList ("/c `"`"{0}`" `"{1}`" >> `"{2}`" 2>&1`"" -f $s.exe, $s.script, $console)
    $code = $p.ExitCode
    Write-Launch ("{0} exited with code {1}" -f $s.script, $code)
    if ($code -eq 0 -or -not $s.retry) { break }
    if ((Get-DoneCount) -gt $before) { $fruitless = 0 } else { $fruitless++ }
    if ($fruitless -ge $MAX_FRUITLESS) {
      Write-Launch ("{0} failed {1} times in a row without finishing a fold; moving on" -f $s.script, $MAX_FRUITLESS)
      break
    }
  }
}
Write-Launch '==== Stage 2 launcher (D14) finished'
[void][Win32.Power]::SetThreadExecutionState($ES_CONTINUOUS)
