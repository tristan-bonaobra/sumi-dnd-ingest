@echo off
uv run pyinstaller main.spec
if %errorlevel% neq 0 exit /b
dist\main.exe
pause