@echo off
REM ============================================================================
REM  Installer_dans_DaVinci.bat - Double-clique pour installer les scripts
REM  "Taches ingrates" dans DaVinci Resolve (version gratuite ou Studio).
REM
REM  Ils apparaitront ensuite dans Resolve : Workspace > Scripts > Taches ingrates
REM  Relance ce fichier apres chaque mise a jour des scripts.
REM ============================================================================

cd /d "%~dp0"
set "CIBLE=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility\Taches ingrates"

if not exist "%APPDATA%\Blackmagic Design\DaVinci Resolve" (
    echo.
    echo  DaVinci Resolve ne semble pas installe pour cet utilisateur Windows.
    echo  Dossier attendu : %APPDATA%\Blackmagic Design\DaVinci Resolve
    echo.
    pause
    exit /b 1
)

if not exist "%CIBLE%" mkdir "%CIBLE%"
copy /Y "1_Preparer_le_projet.py"    "%CIBLE%\" >nul
copy /Y "2_Ranger_les_medias.py"     "%CIBLE%\" >nul
copy /Y "3_Renommer_et_nettoyer.py"  "%CIBLE%\" >nul
copy /Y "4_Rendus_en_lot.py"         "%CIBLE%\" >nul

echo.
echo  Scripts installes dans :
echo  %CIBLE%
echo.
echo  Redemarre DaVinci Resolve, puis : Workspace ^> Scripts ^> Taches ingrates
echo  (le compte rendu s'affiche dans Workspace ^> Console)
echo.
pause
