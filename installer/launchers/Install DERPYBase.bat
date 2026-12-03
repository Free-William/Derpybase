@echo off
rem Double-click me on Windows. If SmartScreen asks, choose "More info" then "Run anyway".
title DERPYBase installer
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0DERPYBase\installer\install.ps1" -Source "%~dp0DERPYBase" %*
if errorlevel 1 (
  echo.
  echo Something stopped the install ^(see above^).
  pause
)
