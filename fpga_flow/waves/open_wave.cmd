@echo off
setlocal
set "SCRIPT=%~dp0..\open_wave.sh"
if "%~1"=="" (
  set "WAVE=%~dp0multivector_B_L8.fst"
) else (
  set "WAVE=%~f1"
)
wsl -e bash "%SCRIPT%" "%WAVE%"
endlocal
