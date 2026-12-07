@echo off
rem Stage 2 finish after D15: hhh4 (H, H+W; resumes), ensembles (resumes), summary, C8 diagnostic.
rem Each step runs whatever happened to the one before. Plain cmd chain (no PowerShell launcher:
rem the D12/D14 launchers stopped without trace when the hhh4 step ended, D15). Start/exit lines
rem go to outputs\stage2\run_log.txt; each step's console output to outputs\stage2\console_<name>.txt.
rem Run from model_forecast\:  cmd /c src\stage2_finish_d15.cmd
cd /d "%~dp0.."
set "R=%LOCALAPPDATA%\Programs\R\R-4.6.2\bin\Rscript.exe"
set "PY=..\.venv\Scripts\python.exe"
set "LOG=outputs\stage2\run_log.txt"
>>"%LOG%" echo [%date% %time%] [finish cmd] ==== D15 finish chain started
call :step hhh4 "%R%" src\stage2_run_hhh4.R
call :step ensembles "%R%" src\stage2_run_ensembles.R
call :step summary "%PY%" src\stage2_summarize.py
call :step diag_c8 "%R%" src\stage2_diag_c8.R
>>"%LOG%" echo [%date% %time%] [finish cmd] ==== D15 finish chain finished
exit /b 0

:step
>>"%LOG%" echo [%date% %time%] [finish cmd] starting %3
%2 %3 >> "outputs\stage2\console_%1.txt" 2>&1
>>"%LOG%" echo [%date% %time%] [finish cmd] %3 exited with code %errorlevel%
exit /b 0
