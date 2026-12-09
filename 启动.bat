@echo off
rem ---------------------------------------------------------------
rem  Blender Render Queue - launcher
rem  Finds a windowless Python 3 and starts app.py next to this file.
rem  Keep this file ASCII-only: cmd parses it as the OEM codepage.
rem ---------------------------------------------------------------
setlocal enabledelayedexpansion
cd /d "%~dp0"

set "PYW="

rem 1) pythonw.exe on PATH
for %%P in (pythonw.exe) do if not defined PYW set "PYW=%%~$PATH:P"

rem 2) python.exe on PATH -> use the pythonw next to it
if not defined PYW (
  for %%P in (python.exe) do if not defined PYW if exist "%%~$PATH:P" (
    for %%Q in ("%%~dp$PATH:Ppythonw.exe") do if exist "%%~Q" set "PYW=%%~Q"
  )
)

rem 3) standard per-user / per-machine install locations
if not defined PYW for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if not defined PYW if exist "%%~D\pythonw.exe" set "PYW=%%~D\pythonw.exe"
if not defined PYW for /d %%D in ("%ProgramFiles%\Python3*") do if not defined PYW if exist "%%~D\pythonw.exe" set "PYW=%%~D\pythonw.exe"
if not defined PYW for /d %%D in ("%ProgramFiles(x86)%\Python3*") do if not defined PYW if exist "%%~D\pythonw.exe" set "PYW=%%~D\pythonw.exe"
if not defined PYW for /d %%D in ("C:\Python3*") do if not defined PYW if exist "%%~D\pythonw.exe" set "PYW=%%~D\pythonw.exe"

rem 4) portable installs outside PATH: <drive>:\Python and <drive>:\Python3x
if not defined PYW for %%d in (C D E F G H) do (
  if not defined PYW if exist "%%d:\Python\pythonw.exe" set "PYW=%%d:\Python\pythonw.exe"
  if not defined PYW for /d %%D in ("%%d:\Python3*") do if not defined PYW if exist "%%~D\pythonw.exe" set "PYW=%%~D\pythonw.exe"
)

if defined PYW (
  start "" "!PYW!" "%~dp0app.py" >nul 2>&1 <nul
  exit /b 0
)

rem 5) the py launcher
for %%P in (pyw.exe) do if exist "%%~$PATH:P" (
  start "" "%%~$PATH:P" -3 "%~dp0app.py" >nul 2>&1 <nul
  exit /b 0
)

echo.
echo  Python 3 was not found on this computer.
echo  Install it from https://www.python.org/downloads/windows/
echo  (tick "Add python.exe to PATH"), then run this file again.
echo.
if not defined BRQ_NO_PAUSE pause
