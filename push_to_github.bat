@echo off
cd /d "%~dp0"
echo.
echo === Publish SPRC Data to GitHub Pages ===
echo.
set /p REPO_URL=Paste your new GitHub repository URL (e.g. https://github.com/username/sprc-data.git): 
if "%REPO_URL%"=="" (
  echo No URL entered. Cancelled.
  pause
  exit /b 1
)
git remote remove origin 2>nul
git remote add origin "%REPO_URL%"
git branch -M main
echo.
echo Pushing to GitHub (sign in via the GitHub browser popup if asked)...
git push -u origin main
echo.
echo Done! Now go to your GitHub repo -> Settings -> Pages -> Source: select "GitHub Actions".
pause
