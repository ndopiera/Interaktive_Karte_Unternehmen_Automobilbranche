@echo off
cd /d "%~dp0"
py -3 export_geojson.py --preview
pause
