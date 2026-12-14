@echo off
setlocal
cd /d "%~dp0"
py -3 -X utf8 -B -m zhihutext menu
pause
