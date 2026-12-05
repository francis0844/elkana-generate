@echo off
rem Windows: double-click this file to install Elkana Generate.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
echo.
if %ERRORLEVEL%==0 (echo All set. Restart your AI app ^(Claude, Codex, Cursor, ...^) so it loads the skill.) else (echo See STILL TO DO above, then run this file again.)
pause
