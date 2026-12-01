@echo off
setlocal EnableExtensions
title EMBER - GitHub Update

cd /d "%~dp0"

echo.
echo ========================================
echo          EMBER GITHUB UPDATE
echo ========================================
echo.

if not exist ".git" goto no_git
where git >nul 2>nul
if errorlevel 1 goto no_git_install

set "BRANCH="
for /f "delims=" %%B in ('git branch --show-current 2^>nul') do set "BRANCH=%%B"
if not "%BRANCH%"=="main" goto wrong_branch

set "REMOTE="
for /f "delims=" %%R in ('git remote get-url origin 2^>nul') do set "REMOTE=%%R"
if not defined REMOTE goto no_remote

echo Project: %CD%
echo Branch : %BRANCH%
echo Remote : %REMOTE%
echo.

echo [1/4] Staging local changes...
git add -A
if errorlevel 1 goto failed

git diff --cached --quiet
if errorlevel 1 (
    echo [2/4] Creating commit...
    git commit -m "EMBER update"
    if errorlevel 1 goto failed
) else (
    echo [2/4] No new file changes to commit.
)

echo.
echo [3/4] Fetching latest GitHub changes...
git fetch origin
if errorlevel 1 goto fetch_failed

echo Rebasing local commits onto origin/main...
git rebase origin/main
if errorlevel 1 goto rebase_failed

echo.
echo [4/4] Pushing to GitHub...
git push -u origin main
if errorlevel 1 goto push_failed

echo.
echo ========================================
echo       UPDATE COMPLETED SUCCESSFULLY
echo ========================================
echo.
git log -1 --oneline
echo.
git status --short
echo.
echo Your local EMBER project is synced with GitHub.
pause
exit /b 0

:no_git
echo ERROR: .git folder not found.
echo Put this BAT file in the EMBER project root folder.
goto stop

:no_git_install
echo ERROR: Git was not found in PATH.
echo Install Git for Windows or fix the PATH setting.
goto stop

:wrong_branch
echo ERROR: Current branch is "%BRANCH%", not "main".
echo Switch to main before running this updater.
goto stop

:no_remote
echo ERROR: Git remote "origin" is not configured.
echo Check the repository remote with: git remote -v
goto stop

:fetch_failed
echo ERROR: Could not fetch from GitHub.
echo Check your internet connection and GitHub authentication.
goto stop

:rebase_failed
echo.
echo UPDATE PAUSED: Git found a rebase conflict.
echo No force-push was attempted. Your commits and files are still local.
echo.
echo Run: git status
echo Resolve the listed file conflicts, then run:
echo git add ^<resolved-file^>
echo git rebase --continue
echo.
echo To cancel the rebase instead, run: git rebase --abort
goto stop

:push_failed
echo ERROR: Push was rejected or could not complete.
echo Your local commit is kept. Review the message above before retrying.
goto stop

:failed
echo ERROR: A Git command failed. Review the message above.
goto stop

:stop
echo.
pause
exit /b 1
