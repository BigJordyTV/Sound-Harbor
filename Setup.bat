@echo off
setlocal
cd /d "%~dp0"
set "app=%LOCALAPPDATA%\SoundHarbor\versions\2.1.0"
if /i "%CD%"=="%app%" goto installed
if exist "SamplePacks\samples-01.zip" (
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 unpack_samples.py
    ) else (
        python unpack_samples.py
    )
    if errorlevel 1 goto failed
)
if not exist "%app%" mkdir "%app%"
for %%F in (personal_music.py harbor_library.py catalog.json Samples.txt engine.py editor.py launcher.pyw shortcuts.py requirements.txt README.txt Setup.bat) do (
    copy /Y "%%~F" "%app%\%%~F" >nul
    if errorlevel 1 goto failed
)
if not exist "%app%\Library" mkdir "%app%\Library"
copy /Y "Library\*.ogg" "%app%\Library\" >nul
if errorlevel 1 goto failed
cd /d "%app%" || goto failed
:installed
echo Installing Sound Harbor 2.1.0
if exist ".venv\Scripts\python.exe" goto dependencies
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3.12 -c "import sys; print(sys.version)" >nul 2>nul
if not errorlevel 1 (
    py -3.12 -m venv .venv
    goto checkvenv
)
py -3.13 -c "import sys; print(sys.version)" >nul 2>nul
if not errorlevel 1 (
    py -3.13 -m venv .venv
    goto checkvenv
)
:fallback
python -c "import sys; assert sys.version_info >= (3,11)" >nul 2>nul
if errorlevel 1 goto nopython
python -m venv .venv
:checkvenv
if not exist ".venv\Scripts\python.exe" goto failed
:dependencies
echo Installing required packages in a private app environment...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -c "import wx, win32com.client; from engine import find_tools; print(find_tools())"
if not errorlevel 1 goto success
echo FFmpeg may not be installed. You can install the Gyan FFmpeg package using Windows Package Manager.
choice /c YN /m "Install FFmpeg with winget now"
if errorlevel 2 goto manual
where winget >nul 2>nul
if errorlevel 1 goto manual
winget install --id Gyan.FFmpeg --exact --accept-source-agreements --accept-package-agreements
if errorlevel 1 goto manual
echo FFmpeg installation command completed. Close this window and launch the app from File Explorer.
echo If FFmpeg is not detected, sign out and back in to refresh PATH, or use the manual instructions.
goto success
:manual
echo See README.txt for manual installation. The app can edit projects before FFmpeg is available.
goto success
:nopython
echo Python 3.12 or 3.13 is recommended. Install Python from python.org or the Microsoft Store, then run Setup again.
pause
exit /b 1
:failed
echo Setup failed. Read the error above. See README.txt for troubleshooting.
pause
exit /b 1
:success
".venv\Scripts\python.exe" shortcuts.py
if errorlevel 1 goto failed
echo Setup complete. Check for version 2.1.0 in the window title.
pause
