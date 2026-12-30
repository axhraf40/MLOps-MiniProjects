@echo off
rem Installation du Studio ML local : double-cliquez sur ce fichier.
title Installation du Studio ML local
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0outils\installer.ps1"
echo.
pause
