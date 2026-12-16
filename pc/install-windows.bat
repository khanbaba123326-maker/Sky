@echo off
REM JAY PC TEZ - ek dafa install (free, koi paisa nahi)
cd /d %~dp0
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python download-model.py
echo.
echo Tayyar hai. Ab run.bat chalao aur bolo: chrome kholo
pause
