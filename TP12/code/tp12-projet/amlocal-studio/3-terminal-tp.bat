@echo off
rem Ouvre un terminal PowerShell pret pour les commandes du TP 12 (amlocal a la place de az).
cd /d "%~dp0"
powershell -NoExit -NoProfile -ExecutionPolicy Bypass -File "%~dp0outils\terminal.ps1"
