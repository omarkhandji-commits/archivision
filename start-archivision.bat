@echo off
setlocal

REM Dossier racine du projet
cd /d "%~dp0"

echo ======================================
echo   Lancement d'Archivision (backend + frontend)
echo ======================================
echo.

REM Préparer le .env.local du frontend si absent
if not exist "frontend\.env.local" (
  if exist "frontend\.env.local.example" (
    copy /Y "frontend\.env.local.example" "frontend\.env.local" >nul
    echo [Frontend] Fichier .env.local créé depuis .env.local.example
  )
)

REM 1) Lancer le backend FastAPI sur le port 8010
netstat -ano | findstr ":8010 " >nul
if %errorlevel%==0 (
  echo [Backend] Un service écoute déjà sur le port 8010. Démarrage ignoré.
) else if exist "backend\.venv\Scripts\python.exe" (
  echo [Backend] Démarrage sur http://127.0.0.1:8010 ...
  start "Archivision Backend" cmd /k "cd /d \"%~dp0backend\" && .venv\Scripts\python -m uvicorn app.main:app --reload --port 8010"
) else (
  echo [Backend] ATTENTION : l'environnement .venv n'existe pas encore.
  echo           Ouvre un terminal une fois pour executer :
  echo             cd backend
  echo             python -m venv .venv
  echo             .venv\Scripts\pip install -r requirements.txt
  echo           puis relance ce script.
)

REM 2) Lancer le frontend Next.js sur le port 3001
echo.
netstat -ano | findstr ":3001 " >nul
if %errorlevel%==0 (
  echo [Frontend] Un service écoute déjà sur le port 3001. Démarrage ignoré.
) else (
  echo [Frontend] Démarrage sur http://localhost:3001 ...
  start "Archivision Frontend" cmd /k "cd /d \"%~dp0frontend\" && npm run dev -- --port 3001"
)

REM 3) Attendre un peu puis ouvrir le navigateur
echo.
echo [Navigateur] Ouverture de l'interface dans quelques secondes...
timeout /t 5 /nobreak >nul
start "" "http://localhost:3001"

echo.
echo Archivision est en cours de démarrage. Vous pouvez fermer cette fenêtre.
echo.

endlocal
exit /b 0

