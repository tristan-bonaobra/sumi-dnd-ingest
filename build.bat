@echo off
uv run pyinstaller src/dnd_ingest/main.py --add-data "config.toml;." --add-data "dm;dm" --collect-all tabulate --onefile -c
dist\main.exe
pause