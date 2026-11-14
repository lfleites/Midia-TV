import platform
import psutil
import time
from flask import render_template, jsonify
from . import blueprint

# Tentativa de importação segura
try:
    import speedtest
    SPEEDTEST_AVAILABLE = True
except ImportError:
    SPEEDTEST_AVAILABLE = False

# Inicialização das globais
boot_time = psutil.boot_time()
last_net_io = psutil.net_io_counters()
last_check_time = time.time()

@blueprint.route('/api/speedtest', methods=['POST'])
def run_speedtest():
    if not SPEEDTEST_AVAILABLE:
        return jsonify({"error": "Biblioteca Speedtest não instalada corretamente."}), 500

    try:
        # Usando a sintaxe que funciona com a versão 2.1.3
        st = speedtest.Speedtest(secure=True)
        st.get_best_server()

        download = st.download() / 1_000_000
        upload = st.upload() / 1_000_000
        ping = st.results.ping

        return jsonify({
            "download": round(download, 2),
            "upload": round(upload, 2),
            "ping": round(ping, 0)
        })
    except Exception as e:
        print(f"DEBUG SPEEDTEST: {str(e)}")
        return jsonify({"error": "Ocorreu um erro interno no teste de velocidade."}), 500


@blueprint.route('/admin/status')
def index():
    return render_template('monitor.html', os_name=platform.system())

@blueprint.route('/api/stats')
def stats():
    global last_net_io, last_check_time

    # 1. CPU e Memória (Faltavam estas definições no seu erro)
    cpu_percent = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()

    # 2. Lógica de Temperatura Inteligente
    temp = "N/A"
    try:
        temps = psutil.sensors_temperatures()
        if temps:
            chips_cpu = ['coretemp', 'cpu_thermal', 'k10temp', 'zenpower']
            encontrou = False
            for chip in chips_cpu:
                if chip in temps:
                    for entry in temps[chip]:
                        if "Package" in entry.label or "Composite" in entry.label or "Tdie" in entry.label:
                            temp = entry.current
                            encontrou = True
                            break
                    if not encontrou:
                        temp = sum(e.current for e in temps[chip]) / len(temps[chip])
                        encontrou = True
                    break
            if not encontrou:
                lista_geral = [e.current for entries in temps.values() for e in entries]
                if lista_geral: temp = max(lista_geral)
    except:
        temp = "N/A"

    # 3. Uptime
    uptime_seconds = int(time.time() - boot_time)
    uptime_str = f"{uptime_seconds // 3600}h {(uptime_seconds % 3600) // 60}m"

    # 4. Velocidade de Rede (Cálculo da diferença)
    current_net_io = psutil.net_io_counters()
    now = time.time()
    elapsed = now - last_check_time

    if elapsed <= 0:
        net_down = 0
        net_up = 0
    else:
        net_down = round(((current_net_io.bytes_recv - last_net_io.bytes_recv) / elapsed) / 1024, 1)
        net_up = round(((current_net_io.bytes_sent - last_net_io.bytes_sent) / elapsed) / 1024, 1)

    last_net_io = current_net_io
    last_check_time = now

    # 5. Disco
    disk = psutil.disk_usage('/')

    return jsonify({
        "cpu": cpu_percent,
        "temp": temp,
        "uptime": uptime_str,
        "ram_percent": mem.percent,
        "ram_used": round(mem.used / (1024**3), 2),
        "ram_total": round(mem.total / (1024**3), 2),
        "swap_percent": swap.percent,
        "disk_percent": disk.percent,
        "net_down": net_down,
        "net_up": net_up
    })
