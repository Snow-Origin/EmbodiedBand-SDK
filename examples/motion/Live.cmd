@echo off
setlocal
pushd "%~dp0..\.."
set "PYTHONPATH=%CD%\sdk\python\src"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" examples\python\10_live_motion.py
) else (
    py -3 examples\python\10_live_motion.py
)
if errorlevel 1 (
    echo Install Python 3.10+ and the local SDK as shown in examples\python\README.md.
    pause
)
popd
