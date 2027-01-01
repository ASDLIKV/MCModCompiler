@echo off
chcp 437 >nul
setlocal EnableDelayedExpansion
set "ROOT=%~dp0"
cd /d "%ROOT%"

REM Single entry: deploy embedded environment then launch.
REM Optional: call run.bat --setup-only   (used by build.bat, no GUI, no pause)

set "SETUPONLY="
if /i "%~1"=="--setup-only" set "SETUPONLY=1"

set "VENDOR=%ROOT%vendor"
set "PYDIR=%VENDOR%\python"
set "PYEXE=%PYDIR%\python.exe"
set "SITE=%VENDOR%\site-packages"
set "CACHE=%VENDOR%\_cache"
set "PYZIP="
set "PYURL=https://www.python.org/ftp/python/3.10.11/python-3.10.11-embed-amd64.zip"
set "MIRROR=https://npmmirror.com/mirrors/python/python-3.10.11/python-3.10.11-embed-amd64.zip"
set "GETPIP="
set "PIPWHL="

echo ========================================
echo MC Mod Compiler
echo Deploy embedded Python then launch
echo ========================================
echo.

if not exist "%VENDOR%" mkdir "%VENDOR%"
if not exist "%SITE%" mkdir "%SITE%"
if not exist "%CACHE%" mkdir "%CACHE%"

REM 1. Find local cache.
for %%N in (py_embed.zip python-3.10.11-embed-amd64.zip) do (
    if not defined PYZIP if exist "%VENDOR%\%%N" set "PYZIP=%VENDOR%\%%N"
)
if not defined PYZIP if exist "%CACHE%\py_embed.zip" set "PYZIP=%CACHE%\py_embed.zip"
if not defined PYZIP if exist "%CACHE%\python-3.10.11-embed-amd64.zip" set "PYZIP=%CACHE%\python-3.10.11-embed-amd64.zip"
if not defined PYZIP if exist "%ROOT%py_embed.zip" set "PYZIP=%ROOT%py_embed.zip"
if not defined PYZIP if exist "%ROOT%python-3.10.11-embed-amd64.zip" set "PYZIP=%ROOT%python-3.10.11-embed-amd64.zip"

REM 2. Extract cache if python.exe missing. Never use system Python.
if not exist "%PYEXE%" (
    if not defined PYZIP (
        echo INFO: No local cache. Downloading embedded Python 3.10...
        set "PYZIP=%VENDOR%\py_embed.zip"
        powershell -Command "try { Invoke-WebRequest -Uri '!PYURL!' -OutFile '!PYZIP!' -ErrorAction Stop } catch { Invoke-WebRequest -Uri '!MIRROR!' -OutFile '!PYZIP!' }"
    ) else (
        echo INFO: Using local cache: !PYZIP!
    )
    if exist "!PYZIP!" (
        echo INFO: Extracting...
        powershell -Command "Expand-Archive -Path '!PYZIP!' -DestinationPath '%PYDIR%' -Force"
    ) else (
        echo ERROR: Cache missing and download failed. Check network.
        if not defined SETUPONLY pause
        exit /b 1
    )
) else (
    echo INFO: Embedded python.exe already present.
)

if not exist "%PYEXE%" (
    echo ERROR: Extract failed, python.exe not found.
    if not defined SETUPONLY pause
    exit /b 1
)

REM 3. Rewrite _pth every run (idempotent).
for %%F in ("%PYDIR%\python*._pth") do (
    >"%%F" echo python310.zip
    >>"%%F" echo .
    >>"%%F" echo Lib\site-packages
    >>"%%F" echo ..\site-packages
    >>"%%F" echo ..\..
    >>"%%F" echo import site
)

set "PY=%PYEXE%"
set "PATH=%SITE%\PySide6;%PATH%"
echo OK: Embedded Python ready.
if defined PYZIP echo OK: Cache kept: !PYZIP!

REM 4. Skip heavy install if PySide6 is already there.
if exist "%SITE%\PySide6\__init__.py" goto READY

REM 5. Find local pip bootstrap cache.
if exist "%CACHE%\get-pip.py" set "GETPIP=%CACHE%\get-pip.py"
if not defined GETPIP if exist "%VENDOR%\get-pip.py" set "GETPIP=%VENDOR%\get-pip.py"
if not defined GETPIP if exist "%ROOT%get-pip.py" set "GETPIP=%ROOT%get-pip.py"
for %%F in ("%CACHE%\pip-*.whl" "%VENDOR%\pip-*.whl" "%ROOT%pip-*.whl") do (
    if not defined PIPWHL if exist "%%~fF" set "PIPWHL=%%~fF"
)

echo INFO: Installing PySide6-Essentials (QtCore/Gui/Widgets only)...
"%PY%" -m ensurepip --upgrade >nul 2>nul
if not errorlevel 1 goto PIPREADY

if defined GETPIP goto USE_GETPIP
if defined PIPWHL goto USE_WHL
goto DL_GETPIP

:USE_GETPIP
echo INFO: Using local get-pip.py: !GETPIP!
"%PY%" "!GETPIP!" --no-warn-script-location --no-setuptools --no-wheel
goto PIPREADY

:USE_WHL
echo INFO: Using local pip wheel: !PIPWHL!
"%PY%" -c "import sys; sys.path.insert(0, r'!PIPWHL!'); from pip._internal.cli.main import main; sys.exit(main(['install','--no-warn-script-location','--target',r'%SITE%',r'!PIPWHL!']))"
goto PIPREADY

:DL_GETPIP
echo INFO: Bootstrapping pip (downloading pip wheel from mirror)...
powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; $ok=$false; foreach($idx in @('https://pypi.tuna.tsinghua.edu.cn/simple/pip/','https://mirrors.aliyun.com/pypi/simple/pip/')){ try { $h=(Invoke-WebRequest -Uri $idx -TimeoutSec 20 -UseBasicParsing).Content; $m=[regex]::Matches($h,'href=[\x27\x22]([^\x27\x22>]*pip-[0-9][^\x27\x22>]*py3-none-any\.whl)'); if($m.Count -gt 0){ $u=$m[$m.Count-1].Groups[1].Value; if($u -notmatch '^https?:'){ $u=$idx.TrimEnd('/')+'/'+$u.TrimStart('/') }; Invoke-WebRequest -Uri $u -OutFile '%CACHE%\pip.whl' -TimeoutSec 60 -UseBasicParsing; $ok=$true; break } }catch{} }; if(-not $ok){ exit 1 }"
if not exist "%CACHE%\pip.whl" goto NOPIP
echo INFO: Installing pip wheel into site-packages...
"%PY%" -c "import sys; sys.path.insert(0, r'%CACHE%\pip.whl'); from pip._internal.cli.main import main; sys.exit(main(['install','--no-warn-script-location','--target',r'%SITE%',r'%CACHE%\pip.whl']))"
goto PIPREADY

:NOPIP
echo ERROR: Could not download pip wheel.
echo HINT: put get-pip.py or pip-*.whl into vendor\_cache then rerun run.bat
if not defined SETUPONLY pause
exit /b 1

:PIPREADY
REM 6. Early stop if pip is still missing.
"%PY%" -m pip --version >nul 2>nul
if errorlevel 1 goto NOPIP2
goto PIPOK

:NOPIP2
echo ERROR: pip bootstrap failed.
echo HINT: put get-pip.py or pip-*.whl into vendor\_cache then rerun run.bat
if not defined SETUPONLY pause
exit /b 1

:PIPOK

"%PY%" -m pip install PySide6-Essentials==6.9.0 -t "%SITE%" -i https://pypi.tuna.tsinghua.edu.cn/simple --quiet
if errorlevel 1 (
    echo WARN: Install failed, retry default source...
    "%PY%" -m pip install PySide6-Essentials==6.9.0 -t "%SITE%" --quiet
)

:READY
echo INFO: Verifying...
"%PY%" -c "import PySide6, app; print('SUCCESS: runtime and app package OK')" 2>nul
if errorlevel 1 (
    echo ERROR: Verification failed. Check vendor\site-packages and app folder.
    if not defined SETUPONLY pause
    exit /b 1
)
if defined SETUPONLY (
    echo DONE: Environment ready.
    exit /b 0
)

REM 7. Launch GUI.
echo INFO: Launching MC Mod Compiler...
"%PY%" "%ROOT%main.py" %*
if errorlevel 1 pause
endlocal
