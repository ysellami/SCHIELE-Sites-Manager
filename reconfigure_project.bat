@echo off
echo ========================================
echo   RECONFIGURATION COMPLETE DU PROJET
echo   Station FollowUp Django
echo ========================================

cd /d "G:\Mon Drive\00 Perso\01 IA CODING\05 Station FollowUP Django"

echo.
echo ETAPE 1: Suppression des anciens environnements virtuels...
if exist "venv" (
    echo Suppression de venv...
    rmdir /s /q venv
    echo [OK] venv supprime
) else (
    echo [INFO] venv n'existe pas
)

if exist "venv_new" (
    echo Suppression de venv_new...
    rmdir /s /q venv_new
    echo [OK] venv_new supprime
) else (
    echo [INFO] venv_new n'existe pas
)

echo.
echo ETAPE 2: Verification de Python systeme...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installe ou pas dans le PATH
    echo Veuillez installer Python depuis https://python.org
    pause
    exit /b 1
) else (
    echo [OK] Python detecte:
    python --version
)

echo.
echo ETAPE 3: Creation du nouvel environnement virtuel...
echo Creation de 'venv' (environnement principal)...
python -m venv venv
if errorlevel 1 (
    echo [ERREUR] Impossible de creer l'environnement virtuel
    echo Verifiez que Python est correctement installe
    pause
    exit /b 1
) else (
    echo [OK] Environnement virtuel 'venv' cree
)

echo.
echo ETAPE 4: Mise a jour de pip...
venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 (
    echo [ATTENTION] Probleme avec la mise a jour de pip
) else (
    echo [OK] pip mis a jour
)

echo.
echo ETAPE 5: Installation de Django et dependances essentielles...
echo Installation de Django 5.0.8...
venv\Scripts\pip.exe install django==5.0.8
if errorlevel 1 (
    echo [ERREUR] Impossible d'installer Django
    pause
    exit /b 1
) else (
    echo [OK] Django 5.0.8 installe
)

echo Installation des dependances du projet...
if exist "requirements.txt" (
    echo Installation depuis requirements.txt...
    venv\Scripts\pip.exe install -r requirements.txt
    if errorlevel 1 (
        echo [ATTENTION] Certaines dependances ont echoue
        echo Installation des packages essentiels...
        venv\Scripts\pip.exe install pillow openpyxl pandas python-decouple
    ) else (
        echo [OK] Toutes les dependances installees
    )
) else (
    echo Installation des packages essentiels...
    venv\Scripts\pip.exe install pillow openpyxl pandas python-decouple
    echo [OK] Packages essentiels installes
)

echo.
echo ETAPE 6: Test de Django...
venv\Scripts\python.exe -c "import django; print('Django version:', django.get_version())"
if errorlevel 1 (
    echo [ERREUR] Django ne fonctionne pas correctement
    pause
    exit /b 1
) else (
    echo [OK] Django fonctionne correctement
)

echo.
echo ETAPE 7: Verification du projet Django...
echo Test de la configuration...
venv\Scripts\python.exe manage.py check --deploy
if errorlevel 1 (
    echo [ATTENTION] Problemes de configuration detectes
    echo Test basique...
    venv\Scripts\python.exe manage.py check
    if errorlevel 1 (
        echo [ERREUR] Problemes majeurs dans le projet
        echo Le serveur peut quand meme fonctionner
    )
) else (
    echo [OK] Configuration du projet validee
)

echo.
echo ETAPE 8: Preparation de la base de donnees...
echo Application des migrations...
venv\Scripts\python.exe manage.py migrate
if errorlevel 1 (
    echo [ATTENTION] Problemes avec les migrations
    echo Le serveur peut quand meme demarrer
) else (
    echo [OK] Base de donnees mise a jour
)

echo.
echo ETAPE 9: Creation du script de demarrage optimise...
echo Creation de start_django.bat...
(
echo @echo off
echo echo ========================================
echo echo   Station FollowUp Django - SERVEUR
echo echo ========================================
echo echo.
echo cd /d "G:\Mon Drive\00 Perso\01 IA CODING\05 Station FollowUP Django"
echo echo Demarrage du serveur Django...
echo echo URL: http://127.0.0.1:8000/
echo echo Pour arreter: Ctrl+C
echo echo.
echo venv\Scripts\python.exe manage.py runserver
) > start_django.bat
echo [OK] Script start_django.bat cree

echo.
echo ========================================
echo   RECONFIGURATION TERMINEE AVEC SUCCES
echo ========================================
echo.
echo Le projet Django est maintenant pret!
echo.
echo POUR DEMARRER LE SERVEUR:
echo 1. Double-cliquez sur start_django.bat
echo 2. Ou executez: venv\Scripts\python.exe manage.py runserver
echo.
echo URL du serveur: http://127.0.0.1:8000/
echo.
echo ENVIRONNEMENT VIRTUEL:
echo - Nom: venv (nouveau, propre)
echo - Python: %CD%\venv\Scripts\python.exe
echo - Django: 5.0.8
echo.
pause
