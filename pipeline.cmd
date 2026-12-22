@echo off
wsl --cd "%~dp0." -- bash ./pipeline.sh %*
