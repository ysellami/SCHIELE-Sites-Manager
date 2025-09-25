@echo off
echo ========================================
echo    Station FollowUp Django Server
echo ========================================
echo.

cd /d "G:\Mon Drive\00 Perso\01 IA CODING\05 Station FollowUP Django"

echo 🔍 Verification de l'environnement...
venv_new\Scripts\python.exe -c "import django; print('✅ Django version:', django.get_version())"

echo.
echo 🔧 Verification du systeme...
venv_new\Scripts\python.exe manage.py check

echo.
echo 🚀 Demarrage du serveur Django...
echo 🌐 URL: http://127.0.0.1:8000/
echo 🔑 Connexion: http://127.0.0.1:8000/users/login/
echo 📁 Import: http://127.0.0.1:8000/import-export/sites/import/create/
echo.
echo Appuyez sur Ctrl+C pour arreter le serveur
echo.

venv_new\Scripts\python.exe manage.py runserver
