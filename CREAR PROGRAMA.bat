@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set "ROOT=%~dp0"
set "APP=%ROOT%AImCoach"
title AImCoach - Crear el programa

echo.
echo  ==============================================
echo    CS2 AIM COACH - Crear el programa portable
echo  ==============================================
echo.
echo  Solo hace falta UNA vez. Tarda unos 5-10 minutos.
echo  Al terminar tendras la carpeta "AImCoach" con el .exe dentro.
echo.

rem --- Buscar Python 3.10 - 3.13 ---
set "PY="
for %%V in (3.12 3.13 3.11 3.10) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>nul && set "PY=py -%%V"
  )
)
if not defined PY (
  python -c "import sys; sys.exit(0 if (3,10)<=sys.version_info[:2]<=(3,13) else 1)" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo  [X] No encuentro Python 3.10 - 3.13.
  echo      Instala Python 3.12 desde https://www.python.org/downloads/
  echo      y marca la casilla "Add python.exe to PATH". Luego vuelve a abrir este archivo.
  echo.
  pause
  exit /b 1
)
echo  [1/5] Python: !PY!

cd /d "%ROOT%codigo"
if not exist ".entorno\Scripts\python.exe" (
  echo  [2/5] Preparando el entorno...
  !PY! -m venv .entorno
  if errorlevel 1 goto :error
) else (
  echo  [2/5] Entorno ya preparado.
)
set "VPY=%ROOT%codigo\.entorno\Scripts\python.exe"

echo  [3/5] Instalando dependencias...
"%VPY%" -m pip install --upgrade pip >nul
"%VPY%" -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :error

echo  [4/5] Creando el programa...
if exist ".build" rmdir /s /q ".build"
"%VPY%" -m PyInstaller --noconfirm --clean --distpath ".build\dist" --workpath ".build\work" cs2aimcoach.spec
if errorlevel 1 goto :error

echo  [5/5] Colocando el programa...
rem Si ya habia una version, se conservan tus informes (carpeta Datos).
if exist "%APP%\Datos" (
  if exist ".build\Datos" rmdir /s /q ".build\Datos"
  move "%APP%\Datos" ".build\Datos" >nul
)
if exist "%APP%" rmdir /s /q "%APP%"
move ".build\dist\AImCoach" "%APP%" >nul
if errorlevel 1 goto :error
if exist ".build\Datos" move ".build\Datos" "%APP%\Datos" >nul
copy /y "%ROOT%LEEME.txt" "%APP%\LEEME.txt" >nul
copy /y "%ROOT%codigo\AImCoach.exe.config" "%APP%\AImCoach.exe.config" >nul
rmdir /s /q ".build"

echo.
echo  ==============================================
echo    LISTO
echo  ==============================================
echo.
echo  Tu programa:  AImCoach\AImCoach.exe
echo.
echo  La carpeta "AImCoach" es portable: muevela donde quieras
echo  (escritorio, otro disco, un USB). Ya no necesitas Python
echo  ni la carpeta "codigo".
echo.
choice /c SN /n /m "  Crear acceso directo en el escritorio? [S/N] "
if errorlevel 2 goto :fin
powershell -NoProfile -Command "$d=[Environment]::GetFolderPath('Desktop');$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'AImCoach.lnk'));$s.TargetPath='%APP%\AImCoach.exe';$s.WorkingDirectory='%APP%';$s.IconLocation='%APP%\AImCoach.exe,0';$s.Save()"
echo  Acceso directo creado.
:fin
explorer "%APP%"
echo.
pause
exit /b 0

:error
echo.
echo  [X] Algo ha fallado. Copia el texto de arriba y pasamelo para arreglarlo.
echo.
pause
exit /b 1
