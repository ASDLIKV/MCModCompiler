@echo off
chcp 437 >nul
setlocal
set "ROOT=%~dp0"
cd /d "%ROOT%"

call "%ROOT%run.bat" --setup-only
if errorlevel 1 (
    echo ERROR: Environment deploy failed.
    pause
    exit /b 1
)

set "PY=%ROOT%vendor\python\python.exe"
if not exist "%PY%" (
    echo ERROR: Embedded Python missing.
    pause
    exit /b 1
)

"%PY%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
    echo INFO: Installing PyInstaller...
    "%PY%" -m pip install pyinstaller -t "%ROOT%vendor\site-packages" -i https://pypi.tuna.tsinghua.edu.cn/simple --quiet
)

echo INFO: Building MCModCompiler.exe ...
"%PY%" -m PyInstaller --noconfirm --clean --windowed --name MCModCompiler --distpath "%ROOT%dist" --workpath "%ROOT%build_tmp" --specpath "%ROOT%" --add-data "app;app" "%ROOT%main.py"
if errorlevel 1 (
    echo ERROR: Build failed.
    pause
    exit /b 1
)
echo.
echo DONE: Output in dist folder.
pause
endlocal
