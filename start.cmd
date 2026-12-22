@echo off
:: Windows double-click launcher for Zhihu-Spider interactive menu
setlocal
cd /d "%~dp0"
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 goto try_python
py -3 -X utf8 -B -m zhihutext menu
goto done
:try_python
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 goto missing
python -X utf8 -B -m zhihutext menu
goto done
:missing
echo Please install Python 3.10 or later, select "Add Python to PATH", then open start.cmd again.
echo https://www.python.org/downloads/windows/
:done
pause
