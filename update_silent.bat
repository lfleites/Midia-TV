@echo off
:: 1. Entra na pasta e instala dependências sem mostrar logs longos
cd /d C:\midia_tv
call venv\Scripts\activate
pip install -r requirements.txt --quiet

:: 2. Mata o processo atual do Python de forma forçada
taskkill /f /im python.exe /t

:: 3. Inicia o sistema de forma oculta usando seu VBS
wscript.exe "C:\midia_tv\start_hidden.vbs"
