@echo off
echo ========================================
echo   NETTOYAGE DES ANCIENS FICHIERS
echo   Station FollowUp Django
echo ========================================

cd /d "G:\Mon Drive\00 Perso\01 IA CODING\05 Station FollowUP Django"

echo.
echo Suppression des anciens fichiers de configuration...

if exist "DEMARRAGE_CORRECT.md" (
    del "DEMARRAGE_CORRECT.md"
    echo [SUPPRIME] DEMARRAGE_CORRECT.md
)

if exist "SOLUTION_DJANGO_ERROR.md" (
    del "SOLUTION_DJANGO_ERROR.md"
    echo [SUPPRIME] SOLUTION_DJANGO_ERROR.md
)

if exist "SOLUTION_URGENTE.md" (
    del "SOLUTION_URGENTE.md"
    echo [SUPPRIME] SOLUTION_URGENTE.md
)

if exist "IMPORT_EXCEL_CORRECTIONS.md" (
    del "IMPORT_EXCEL_CORRECTIONS.md"
    echo [SUPPRIME] IMPORT_EXCEL_CORRECTIONS.md (vide)
)

if exist "GUIDE_IMPORT_EXCEL.md" (
    del "GUIDE_IMPORT_EXCEL.md"
    echo [SUPPRIME] GUIDE_IMPORT_EXCEL.md (vide)
)

echo.
echo Nettoyage des caches Python...
if exist "__pycache__" (
    rmdir /s /q __pycache__
    echo [SUPPRIME] Cache Python racine
)

for /d %%i in (*) do (
    if exist "%%i\__pycache__" (
        rmdir /s /q "%%i\__pycache__"
        echo [SUPPRIME] Cache Python %%i
    )
)

echo.
echo Nettoyage des fichiers temporaires...
if exist "*.pyc" (
    del /s "*.pyc"
    echo [SUPPRIME] Fichiers .pyc
)

if exist "*.pyo" (
    del /s "*.pyo"
    echo [SUPPRIME] Fichiers .pyo
)

echo.
echo ========================================
echo   NETTOYAGE TERMINE
echo ========================================
echo.
echo Fichiers conserves:
echo - reconfigure_project.bat (reconfiguration)
echo - verify_installation.bat (verification)
echo - start_django.bat (demarrage - sera cree)
echo - NOUVEAU_DEMARRAGE.md (guide principal)
echo - clean_old_files.bat (ce script)
echo.
echo Le projet est maintenant propre et pret pour la reconfiguration!
echo.
pause
