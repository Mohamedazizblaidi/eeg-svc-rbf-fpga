@echo off
setlocal
set "SCRIPT=%~dp0open_wave.sh"
set "WAVE=%~dp0edge_wave.fst"
wsl -e bash "%SCRIPT%" "%WAVE%"
endlocal
