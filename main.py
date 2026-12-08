

from flask import Flask, render_template, jsonify
import psutil
import subprocess
import re
import speedtest
import time
import platform

app = Flask(__name__)


# ==============================
# SYSTEM MONITORING
# ==============================

def get_system_info():
    memory = psutil.virtual_memory()

    uptime_seconds = max(
        0,
        int(time.time() - psutil.boot_time())
    )

    return {
        "cpu": psutil.cpu_percent(interval=0.5),
        "ram": memory.percent,
        "ram_used": round(memory.used / (1024 ** 3), 2),
        "ram_total": round(memory.total / (1024 ** 3), 2),
        "uptime_seconds": uptime_seconds
    }


# ==============================
# NETWORK PING MONITORING
# WINDOWS + LINUX COMPATIBLE
# ==============================

def get_ping():

    if platform.system().lower() == "windows":
        command = [
            "ping", "-n", "4", "-w", "1500", "8.8.8.8"
        ]
    else:
        command = [
            "ping", "-c", "4", "-W", "2", "8.8.8.8"
        ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=12
        )

        output = result.stdout + result.stderr

        times = re.findall(
            r"time[=<]\s*(\d+(?:\.\d+)?)\s*ms",
            output,
            re.I
        )

        sent = 4
        received = len(times)

        loss_match = re.search(
            r"\((\d+(?:\.\d+)?)%\s*(?:loss|packet loss)\)",
            output,
            re.I
        )

        packet_loss = (
            float(loss_match.group(1))
            if loss_match
            else round(((sent - received) / sent) * 100)
        )

        average = (
            round(sum(map(float, times)) / received, 2)
            if received else None
        )

        return {
            "average": average,
            "packet_loss": packet_loss,
            "sent": sent,
            "received": received,
            "output": output
        }

    except Exception as error:
        return {
            "error": str(error),
            "average": None,
            "packet_loss": None,
            "output": ""
        }


# ==============================
# DASHBOARD ROUTE
# ==============================

@app.route("/")
def home():
    return render_template("index.html")


# ==============================
# SYSTEM API
# ==============================

@app.route("/api/system")
def system_api():
    return jsonify(get_system_info())


# ==============================
# PING API
# ==============================

@app.route("/api/ping")
def ping_api():
    return jsonify(get_ping())


# ==============================
# INTERNET SPEED TEST API
# ==============================

@app.route("/api/speedtest")
def speedtest_api():
    try:
        test = speedtest.Speedtest()
        test.get_best_server()

        download = round(
            test.download() / 1_000_000, 2
        )

        upload = round(
            test.upload() / 1_000_000, 2
        )

        ping = round(test.results.ping, 2)

        return jsonify({
            "download": download,
            "upload": upload,
            "ping": ping
        })

    except Exception as error:
        return jsonify({
            "error": str(error)
        }), 500


# ==============================
# APPLICATION START
# ==============================

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
