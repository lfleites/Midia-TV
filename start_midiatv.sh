#!/bin/bash
# Espera 5 segundos para a interface gráfica carregar totalmente
sleep 5
cd /opt/midia_tv
# Ativa o venv e roda o app
source venv/bin/activate
python3 app.py
