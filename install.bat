@echo off
rem Install Earth on the MyDU server of this machine.
rem   install.bat "C:\path\to\mydu" [options]
rem The options are those of install.py, for example --position "X Y Z".
setlocal

if "%~1"=="" goto usage
if not exist "%~1\docker-compose.yml" goto usage
set "here=%~dp0"
set "here=%here:~0,-1%"
cd /d "%~1"

set "options="
:options
shift
if "%~1"=="" goto ready
set options=%options% %1
goto options
:ready

set "compose=docker compose"
%compose% version >nul 2>&1
if errorlevel 1 set "compose=docker-compose"
docker info >nul 2>&1
if errorlevel 1 (
    echo Docker does not answer. Is Docker Desktop running?
    exit /b 1
)

call :earth
if not %code%==3 exit /b %code%

echo.
echo The server must restart now. Connected players will be disconnected.
pause
%compose% down
if errorlevel 1 exit /b 1
%compose% up -d kafka postgres mongo rabbitmq redis zookeeper smtp
if errorlevel 1 exit /b 1
echo Waiting for the database...
set tries=0
:database
ping -n 3 127.0.0.1 >nul
%compose% exec -T postgres pg_isready -U postgres >nul 2>&1
if not errorlevel 1 goto database_ready
set /a tries+=1
if %tries% lss 60 goto database
:database_ready
ping -n 6 127.0.0.1 >nul
%compose% up -d front node voxel market orleans constructs backoffice queueing
if errorlevel 1 exit /b 1
ping -n 6 127.0.0.1 >nul
%compose% up -d nodemanager nginx prometheus logrotate
if errorlevel 1 exit /b 1

findstr /c:"finished" "%here%\install_state.json" >nul
if not errorlevel 1 (
    echo.
    echo Done. The planet is installed.
    exit /b 0
)
echo.
echo Last part: the territories and the bot orders. Sign in once more.
call :earth
exit /b %code%

:earth
rem MyDU provides this container with Python for its own administration scripts.
%compose% run --rm -e PYTHONIOENCODING=utf-8:replace -v "%here%:/earth" --entrypoint python3 sandbox /earth/install.py --docker %options%
set code=%errorlevel%
exit /b 0

:usage
echo Usage: install.bat "C:\path\to\mydu" [options]
echo C:\path\to\mydu is the MyDU folder, the one that contains docker-compose.yml.
exit /b 1
