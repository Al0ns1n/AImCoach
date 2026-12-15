@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
rem Abre la app directamente con Python, sin crear el .exe.
cd /d "%~dp0.."
set "PY="
for %%V in (3.12 3.13 3.11 3.10) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>nul && set "PY=py -%%V"
  )
)
if not defined PY set "PY=python"
if not exist ".entorno\Scripts\pythonw.exe" (
  echo Primera vez: instalando dependencias, tarda un par de minutos...
  !PY! -m venv .entorno
  ".entorno\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".entorno\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 ( echo Algo ha fallado instalando dependencias. & pause & exit /b 1 )
)
start "" ".entorno\Scripts\pythonw.exe" app.py
