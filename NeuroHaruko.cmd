@echo off
setlocal
title NeuroHaruko
cd /d "%~dp0"
if not defined NH_HTTP_PORT set "NH_HTTP_PORT=41235"
node bridge\server.js --open
if errorlevel 1 pause
