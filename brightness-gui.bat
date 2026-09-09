@echo off
rem Launch the Monitor Brightness GUI (no console window)
cd /d "%~dp0"
start "" pythonw "%~dp0brightness_gui.py"