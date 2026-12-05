@echo off
rem One pass of BEAST's switchboard loop. Task Scheduler runs this every 5 minutes (see ..\README.md).
rem Edit the three paths below once. The bus is the "Switchboard bus" folder the Google Drive app keeps in step.
set REPO=%USERPROFILE%\Derpybase
set BUS=G:\My Drive\Switchboard bus
set OUT=%USERPROFILE%\switchboard-page
cd /d "%REPO%"
py modules\switchboard\switchboard.py --bus "%BUS%" --as beast-claude --state "%USERPROFILE%\.switchboard.json" tick --out "%OUT%" >> "%USERPROFILE%\switchboard-tick.log" 2>&1
