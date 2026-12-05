@echo off
rem Rebuild the handover kit from the switchboard bus and the memory rows, every few minutes.
rem Edit the three paths, then: schtasks /Create /SC MINUTE /MO 5 /TN "Handover kit" /TR "%USERPROFILE%\Derpybase\modules\handover\windows\kit-tick.cmd"
set REPO=%USERPROFILE%\Derpybase
set BUS=G:\My Drive\Switchboard Bus
set KIT=G:\My Drive\Handover Kit
py "%REPO%\modules\handover\handover.py" build --memory "%KIT%\memory.csv" --bus "%BUS%" --out "%KIT%" >> "%USERPROFILE%\handover-kit.log" 2>&1
