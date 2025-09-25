# Script PowerShell pour démarrer Django
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "    Station FollowUp Django Server" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

Set-Location "G:\Mon Drive\00 Perso\01 IA CODING\05 Station FollowUP Django"

Write-Host "🔍 Vérification de l'environnement..." -ForegroundColor Yellow
& "venv_new\Scripts\python.exe" -c "import django; print('✅ Django version:', django.get_version())"

Write-Host ""
Write-Host "🔧 Vérification du système..." -ForegroundColor Yellow
& "venv_new\Scripts\python.exe" manage.py check

Write-Host ""
Write-Host "🚀 Démarrage du serveur Django..." -ForegroundColor Green
Write-Host "🌐 URL: http://127.0.0.1:8000/" -ForegroundColor White
Write-Host "🔑 Connexion: http://127.0.0.1:8000/users/login/" -ForegroundColor White
Write-Host "📁 Import: http://127.0.0.1:8000/import-export/sites/import/create/" -ForegroundColor White
Write-Host ""
Write-Host "Appuyez sur Ctrl+C pour arrêter le serveur" -ForegroundColor Red
Write-Host ""

& "venv_new\Scripts\python.exe" manage.py runserver
