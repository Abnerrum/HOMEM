@echo off
chcp 65001 >nul
echo ==========================================
echo  INSTALADOR DO MONITOR DE SEGURANCA
echo  (Roda automaticamente ao ligar o PC)
echo ==========================================
echo.

:: Verifica se esta rodando como admin
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [!] ERRO: Execute este arquivo como ADMINISTRADOR!
    echo     Clique com botao direito ^> "Executar como administrador"
    pause
    exit /b 1
)

set "SCRIPT_PATH=%~dp0monitor.py"
set "PYTHON_PATH=C:\Users\lenovo\AppData\Local\Programs\Python\Python314\python.exe"

:: Verifica se o Python existe
if not exist "%PYTHON_PATH%" (
    echo [!] Python nao encontrado em: %PYTHON_PATH%
    echo     Editando para usar 'python.exe' do PATH...
    set "PYTHON_PATH=python.exe"
)

:: Verifica se monitor.py existe
if not exist "%SCRIPT_PATH%" (
    echo [!] monitor.py nao encontrado em: %SCRIPT_PATH%
    pause
    exit /b 1
)

:: Baixa o NSSM (Non-Sucking Service Manager) se nao existir
set "NSSM_PATH=%~dp0nssm.exe"
if not exist "%NSSM_PATH%" (
    echo [*] Baixando NSSM (Service Manager)...
    powershell -Command "Invoke-WebRequest -Uri 'https://nssm.cc/release/nssm-2.24.zip' -OutFile '%TEMP%\nssm.zip'"
    powershell -Command "Expand-Archive -Path '%TEMP%\nssm.zip' -DestinationPath '%TEMP%\nssm' -Force"

    :: Copia o nssm correto (x64)
    if exist "%TEMP%\nssm\nssm-2.24\win64\nssm.exe" (
        copy "%TEMP%\nssm\nssm-2.24\win64\nssm.exe" "%NSSM_PATH%" >nul
    ) else (
        copy "%TEMP%\nssm\nssm-2.24\win32\nssm.exe" "%NSSM_PATH%" >nul
    )

    if not exist "%NSSM_PATH%" (
        echo [!] Falha ao baixar NSSM. Instale manualmente de https://nssm.cc
        pause
        exit /b 1
    )
    echo [OK] NSSM instalado.
)

:: Remove servico antigo se existir
"%NSSM_PATH%" stop MonitorSeguranca >nul 2>&1
"%NSSM_PATH%" remove MonitorSeguranca confirm >nul 2>&1

:: Instala o novo servico
echo [*] Instalando servico "MonitorSeguranca"...
"%NSSM_PATH%" install MonitorSeguranca "%PYTHON_PATH%" "%SCRIPT_PATH%"
"%NSSM_PATH%" set MonitorSeguranca DisplayName "Monitor de Seguranca"
"%NSSM_PATH%" set MonitorSeguranca Description "Sistema de vigilancia de acesso - registra login, IP, tentativas falhas e fotos"
"%NSSM_PATH%" set MonitorSeguranca Start SERVICE_AUTO_START
"%NSSM_PATH%" set MonitorSeguranca AppDirectory "%~dp0"
"%NSSM_PATH%" set MonitorSeguranca AppStdout "%~dp0logs\service_out.log"
"%NSSM_PATH%" set MonitorSeguranca AppStderr "%~dp0logs\service_err.log"
"%NSSM_PATH%" set MonitorSeguranca AppRestartDelay 10000

:: Inicia o servico
echo [*] Iniciando servico...
"%NSSM_PATH%" start MonitorSeguranca

if %errorLevel% equ 0 (
    echo.
    echo ==========================================
    echo  [OK] SERVICO INSTALADO COM SUCESSO!
    echo ==========================================
    echo.
    echo O monitor vai rodar automaticamente:
    echo   - Ao ligar o PC
    echo   - Sempre em background (sem janela)
    echo   - Reinicia sozinho se travar
    echo.
    echo Para ver o status:
    echo   sc query MonitorSeguranca
    echo.
    echo Para parar:
    echo   net stop MonitorSeguranca
    echo.
    echo Para desinstalar:
    echo   %~dp0nssm.exe remove MonitorSeguranca confirm
    echo.
) else (
    echo [!] Erro ao iniciar o servico.
)

pause
