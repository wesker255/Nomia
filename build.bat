@echo off
setlocal
cd /d "%~dp0"
echo === Nomia : construction de l'exe et du setup ===

echo.
echo [1/3] Installation des dependances...
python -m pip install --upgrade pyinstaller requests pillow tkinterdnd2 customtkinter || goto :err

echo.
echo [2/3] Creation de Nomia.exe (dossier dist\Nomia)...
python -m PyInstaller --noconfirm --clean --windowed --name Nomia --icon icon.ico ^
  --collect-all customtkinter --collect-all tkinterdnd2 ^
  --add-data "icon.ico;." ^
  nomia.pyw || goto :err

echo.
echo [3/3] Creation du setup (Inno Setup)...
set "ISCC="
for %%V in (6 7) do (
  if exist "%ProgramFiles(x86)%\Inno Setup %%V\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup %%V\ISCC.exe"
  if exist "%ProgramFiles%\Inno Setup %%V\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup %%V\ISCC.exe"
  if exist "%LocalAppData%\Programs\Inno Setup %%V\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup %%V\ISCC.exe"
)
if not defined ISCC goto :noinno
"%ISCC%" nomia.iss || goto :err

echo.
echo Termine : le setup est dans le dossier Output
goto :end

:noinno
echo.
echo Inno Setup 6 ou 7 est introuvable : https://jrsoftware.org/isdl.php
echo Installe-le puis relance ce script. L'exe est dans dist\Nomia\Nomia.exe
goto :end

:err
echo.
echo ERREUR : voir les messages ci-dessus.
:end
pause
