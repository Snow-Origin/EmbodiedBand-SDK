@echo off
rem Start the Viewer beside this launcher using Python 3.12.
setlocal
pushd "%~dp0" || exit /b 1
py -3.12 "EMGIMUViewer.py" --lang en %*
set "viewer_exit=%errorlevel%"
popd
if not "%viewer_exit%"=="0" pause
exit /b %viewer_exit%
