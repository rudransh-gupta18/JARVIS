"""
services/system.py — Hardware and Process Monitor for Jarvis
"""

import psutil
import platform

def get_ram_usage() -> str:
    ram = psutil.virtual_memory()
    percent = ram.percent
    used_gb = ram.used / (1024 ** 3)
    total_gb = ram.total / (1024 ** 3)
    
    # Get top memory process
    top_proc = "Unknown"
    try:
        procs = sorted(
            [p for p in psutil.process_iter(['name', 'memory_percent']) if p.info['memory_percent'] is not None],
            key=lambda p: p.info['memory_percent'],
            reverse=True
        )
        if procs:
            top_proc = procs[0].info['name']
    except Exception:
        pass

    return f"RAM usage is at {percent:.1f}% ({used_gb:.1f} GB of {total_gb:.1f} GB used). {top_proc} is using the most memory, Sir."


def get_cpu_usage() -> str:
    cpu_percent = psutil.cpu_percent(interval=0.5)
    return f"CPU usage is currently at {cpu_percent}%, Sir."


def get_battery_status() -> str:
    battery = psutil.sensors_battery()
    if not battery:
        return "No battery detected, Sir. This system appears to be on direct power."
    
    status = "plugged in and charging" if battery.power_plugged else "running on battery power"
    return f"Battery is at {battery.percent}%, currently {status}, Sir."


def get_top_processes(count: int = 3) -> str:
    try:
        procs = sorted(
            [p for p in psutil.process_iter(['name', 'memory_percent']) if p.info['memory_percent'] is not None],
            key=lambda p: p.info['memory_percent'],
            reverse=True
        )[:count]
        names = [f"{p.info['name']} ({p.info['memory_percent']:.1f}%)" for p in procs]
        return f"The top {count} memory-consuming applications are: {', '.join(names)}, Sir."
    except Exception as e:
        return f"Could not retrieve process list, Sir: {e}"
