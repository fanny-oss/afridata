@echo off
cd /d "%~dp0.."
set LOG=data\cache\journal_github.txt
echo === GIT === > %LOG%
where git >> %LOG% 2>&1
if errorlevel 1 (
  echo GIT_ABSENT >> %LOG%
  exit /b 1
)
if not exist .github\workflows mkdir .github\workflows
copy /y docs\workflows-a-copier\*.yml .github\workflows\ >> %LOG% 2>&1
if not exist .git git init -b main >> %LOG% 2>&1
git config user.name >nul 2>&1 || git config user.name "Habib FANNY"
git config user.email >nul 2>&1 || git config user.email "fanny-oss@users.noreply.github.com"
git remote remove origin >nul 2>&1
git remote add origin https://github.com/fanny-oss/afridata.git >> %LOG% 2>&1
git branch -M main >> %LOG% 2>&1
echo === ADD === >> %LOG%
git add -A >> %LOG% 2>&1
echo === COMMIT === >> %LOG%
git commit -q -m "Mise a jour AfriData %date% %time:~0,5%" >> %LOG% 2>&1
git log --oneline -3 >> %LOG% 2>&1
git ls-files >> %LOG% 2>&1
echo === PUSH === >> %LOG%
echo Connexion a GitHub : si une fenetre s'ouvre, choisissez "Sign in with your browser".
git push -u origin main >> %LOG% 2>&1
echo PUSH_CODE %errorlevel% >> %LOG%
echo === FINI === >> %LOG%
