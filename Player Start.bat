@echo off
title Player Start
rem Opens the Music Playlist Sorter.
rem cd moves into the folder this file is in, so double clicking it always works.
cd /d "%~dp0"

rem Use python if Windows knows it, otherwise try the py launcher
where python >nul 2>nul
if %errorlevel%==0 (
    python main.py
) else (
    py main.py
)

rem Keeps the window open after you log out so you can read the last message
echo.
pause