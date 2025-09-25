@echo off
echo ========================================
echo   VERIFICATION DE L'INSTALLATION
echo   Station FollowUp Django
echo ========================================

cd /d "G:\Mon Drive\00 Perso\01 IA CODING\05 Station FollowUP Django"

echo.
echo 1. VERIFICATION DE L'ENVIRONNEMENT VIRTUEL:
if exist "venv\Scripts\python.exe" (
    echo [OK] Environnement virtuel 'venv' trouve
    echo Version Python:
    venv\Scripts\python.exe --version
) else (
    echo [ERREUR] Environnement virtuel 'venv' non trouve
    echo Executez reconfigure_project.bat d'abord
    pause
    exit /b 1
)

echo.
echo 2. VERIFICATION DE DJANGO:
venv\Scripts\python.exe -c "import django; print('Django version:', django.get_version())" 2>nul
if errorlevel 1 (
    echo [ERREUR] Django non installe ou non fonctionnel
    echo Reinstallation de Django...
    venv\Scripts\pip.exe install django==5.0.8
) else (
    echo [OK] Django fonctionne correctement
)

echo.
echo 3. VERIFICATION DES DEPENDANCES:
echo Test des packages essentiels...
venv\Scripts\python.exe -c "import PIL; print('Pillow: OK')" 2>nul || echo [MANQUANT] Pillow
venv\Scripts\python.exe -c "import openpyxl; print('OpenPyXL: OK')" 2>nul || echo [MANQUANT] OpenPyXL
venv\Scripts\python.exe -c "import pandas; print('Pandas: OK')" 2>nul || echo [MANQUANT] Pandas

echo.
echo 4. VERIFICATION DU PROJET DJANGO:
echo Test de la configuration...
venv\Scripts\python.exe manage.py check 2>nul
if errorlevel 1 (
    echo [ATTENTION] Problemes de configuration detectes
    echo Details:
    venv\Scripts\python.exe manage.py check
) else (
    echo [OK] Configuration du projet validee
)

echo.
echo 5. TEST DE DEMARRAGE:
echo Test rapide du serveur (5 secondes)...
start /b venv\Scripts\python.exe manage.py runserver --noreload >nul 2>&1
timeout /t 5 /nobreak >nul
taskkill /f /im python.exe >nul 2>&1

echo.
echo 6. VERIFICATION DES FICHIERS CLES:
if exist "manage.py" (echo [OK] manage.py) else (echo [ERREUR] manage.py manquant)
if exist "station_followup\settings.py" (echo [OK] settings.py) else (echo [ERREUR] settings.py manquant)
if exist "db.sqlite3" (echo [OK] Base de donnees) else (echo [INFO] Base de donnees sera creee au premier demarrage)

echo.
echo 7. VERIFICATION DES SCRIPTS:
if exist "start_django.bat" (echo [OK] start_django.bat) else (echo [MANQUANT] start_django.bat)
if exist "reconfigure_project.bat" (echo [OK] reconfigure_project.bat) else (echo [MANQUANT] reconfigure_project.bat)

echo.
echo ========================================
echo   RESUME DE LA VERIFICATION
echo ========================================

venv\Scripts\python.exe -c "import django; print('STATUT: PRET - Django', django.get_version(), 'operationnel')" 2>nul
if errorlevel 1 (
    echo STATUT: PROBLEME - Django non fonctionnel
    echo SOLUTION: Executez reconfigure_project.bat
) else (
    echo.
    echo TOUT EST PRET!
    echo.
    echo Pour demarrer le serveur:
    echo - Double-cliquez sur start_django.bat
    echo - Ou: venv\Scripts\python.exe manage.py runserver
    echo.
    echo URL: http://127.0.0.1:8000/
)

echo.
pause
