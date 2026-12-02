@echo off
chcp 65001 >nul
title Todo
cd /d "%~dp0"
node run-window.js
