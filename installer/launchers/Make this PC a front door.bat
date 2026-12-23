@echo off
setlocal
rem Double-click me on a small PC to make it the front door to your bigger computers.
rem It installs the light DERPYBase (a few MB, no administrator), joins the link your bigger computer made in
rem Google Drive, says hello to that computer and shows its answer. Nothing listens on your network.
rem If SmartScreen asks, choose "More info" then "Run anyway".
title DERPYBase: make this PC a front door
echo.
echo   Making this PC a front door to your bigger computers.
echo   Google Drive for desktop must be signed in here, with the same account as the big computer.
echo.
set "DERPY_CORE=1"
set "DERPY_YES=1"
set "DERPY_NO_OPEN=1"
if not defined DERPY_REF set "DERPY_REF=master"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $r=$env:DERPY_REF; if($r -notmatch '^[A-Za-z0-9._/-]+$' -or $r.Contains('..') -or $r.StartsWith('/') -or $r.EndsWith('/') -or $r.Contains('//')){ throw ('unsafe DERPY_REF: ' + $r) }; irm ('https://raw.githubusercontent.com/Free-William/Derpybase/' + $r + '/installer/install.ps1') | iex"
if errorlevel 1 goto failed
call "%LOCALAPPDATA%\DERPYBase\bin\derpy.cmd" front --hello
if errorlevel 1 goto failed
echo.
echo   All set. Close this window whenever you like.
pause
exit /b 0
:failed
echo.
echo   Something stopped it (see above). Nothing else on this PC was changed.
pause
exit /b 1
