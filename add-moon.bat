@echo off
rem Add the Moon to an Earth that is already installed on the MyDU server of this machine.
rem   add-moon.bat "C:\path\to\mydu" [options]
rem The script asks for the construct id of Earth, or takes it from --earth ID.
if "%~1"=="" (
    echo Usage: add-moon.bat "C:\path\to\mydu" [options]
    exit /b 1
)
call "%~dp0install.bat" %* --add-moon
