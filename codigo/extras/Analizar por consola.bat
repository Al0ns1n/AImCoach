@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
rem Version de consola: arrastra demos (y un video) encima de este archivo.
cd /d "%~dp0.."
set "PY="
for %%V in (3.12 3.13 3.11 3.10) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>nul && set "PY=py -%%V"
  )
)
if not defined PY set "PY=python"
if not exist ".entorno\Scripts\python.exe" (
  echo Primera vez: instalando dependencias...
  !PY! -m venv .entorno
  ".entorno\Scripts\python.exe" -m pip install -r requirements.txt
)
".entorno\Scripts\python.exe" analizar.py %*
echo.
pause
