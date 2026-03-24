#!/usr/bin/env python3
# system_info.py — temperatura, watts, IP, uptime

import re
import socket
import subprocess
import time

import psutil


def get_temperature() -> float:
    try:
        temps = psutil.sensors_temperatures()
        for key in ("cpu_thermal", "cpu-thermal", "coretemp", "bcm2835_thermal"):
            if key in temps:
                return temps[key][0].current
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return int(f.read().strip()) / 1000.0
    except Exception:
        return 0.0

def get_power_watts() -> float:
    """Suma V*I por cada rail del PMIC (vcgencmd)."""
    try:
        out = subprocess.check_output(
            ["vcgencmd", "pmic_read_adc"], text=True, timeout=1
        )
        rails_i: dict = {}
        rails_v: dict = {}
        for line in out.splitlines():
            m = re.search(r'current\((\d+)\)=([0-9.]+)A', line)
            if m:
                rails_i[int(m.group(1))] = float(m.group(2))
            m2 = re.search(r'volt\((\d+)\)=([0-9.]+)V', line)
            if m2:
                rails_v[int(m2.group(1))] = float(m2.group(2))

        # mapeo corriente -> voltaje por rail
        pairs = {
            0: 8,
            1: 9,
            2: 10,
            3: 11,
            4: 12,
            5: 13,
            6: 14,
            7: 15,
            17: 20,
            18: 21,
            16: 19,
            22: 23,
        }
        total = 0.0
        for i_idx, v_idx in pairs.items():
            i_val = rails_i.get(i_idx, 0.0)
            v_val = rails_v.get(v_idx, 0.8) if v_idx is not None else 0.82
            total += i_val * v_val
        return total
    except Exception:
        return 0.0

def get_ip_address() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "Sin red"

def get_uptime() -> str:
    try:
        elapsed = time.time() - psutil.boot_time()
        hours = int(elapsed // 3600)
        mins  = int((elapsed % 3600) // 60)
        return f"{hours}h {mins}m"
    except Exception:
        return "N/A"
