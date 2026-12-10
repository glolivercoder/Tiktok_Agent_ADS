@echo off
chcp 65001 >nul
title TikTok Agent ADS - Inicializador
cd /d "%~dp0"

if not exist "INICIAR_TIKTOK_AGENT_ADS.ps1" (
    echo ERRO: Script PowerShell nao encontrado.
    pause
    exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0INICIAR_TIKTOK_AGENT_ADS.ps1" -ForceRebuild -Detach
set "exitCode=%errorlevel%"
pause
exit /b %exitCode%
