@echo off
echo Parando o sistema Midia TV...

:: Fecha qualquer instância do Python que esteja rodando o Flask
taskkill /f /im python.exe /t

echo Instalando atualizacoes pendentes...
call venv\Scripts\activate
pip install -r requirements.txt

echo Iniciando o sistema novamente...
:: O 'start' abre em uma nova janela para não travar o script atual
start python app.py

echo Sistema reiniciado com sucesso!
pause
