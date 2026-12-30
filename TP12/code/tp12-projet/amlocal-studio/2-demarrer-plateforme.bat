@echo off
rem Demarre la plateforme et ouvre le studio. Laissez cette fenetre ouverte pendant la seance.
title Studio ML local - plateforme (laissez cette fenetre ouverte)
cd /d "%~dp0"
if not exist ".venv\Scripts\amlocal.exe" (
    echo Le Studio ML local n'est pas installe : double-cliquez d'abord sur 1-installer.bat.
    pause
    exit /b 1
)
set "VIRTUAL_ENV=%~dp0.venv"
set "PATH=%~dp0.venv\Scripts;%PATH%"
echo Studio : http://127.0.0.1:8800   -   Pour arreter : Ctrl+C dans cette fenetre.
echo.
amlocal start --open
echo.
pause
