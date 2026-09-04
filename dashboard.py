"""
dashboard.py — Real-time Live HUD & Telemetry Dashboard for Jarvis V2
A modern, dark-themed system monitor displaying AI status, hardware telemetry,
persistent task memory, and live agent activity streams.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
import time
import json
import os
import psutil
from datetime import datetime

class JarvisDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("JARVIS V2 — Command & Telemetry HUD")
        self.root.geometry("980x680")
        self.root.minsize(800, 550)
        self.root.configure(bg="#0b0f19")

        # Configure styles
        self._setup_styles()
        self._build_ui()
        self._start_telemetry_loop()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TProgressbar", thickness=14, troughcolor="#161e2e", background="#38bdf8")

    def _build_ui(self):
        # ── Header ──
        header = tk.Frame(self.root, bg="#111827", height=60, padx=20, pady=10)
        header.pack(fill=tk.X, side=tk.TOP)

        title_lbl = tk.Label(
            header,
            text="⚡ JARVIS V2 COGNITIVE INTERFACE",
            font=("Consolas", 15, "bold"),
            fg="#38bdf8",
            bg="#111827"
        )
        title_lbl.pack(side=tk.LEFT)

        self.status_badge = tk.Label(
            header,
            text="● SYSTEM ACTIVE",
            font=("Consolas", 10, "bold"),
            fg="#4ade80",
            bg="#1f2937",
            padx=12,
            pady=4
        )
        self.status_badge.pack(side=tk.RIGHT)

        # ── Main Content Grid ──
        main_frame = tk.Frame(self.root, bg="#0b0f19", padx=15, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left Column: Hardware & Tasks (350px)
        left_col = tk.Frame(main_frame, bg="#0b0f19", width=340)
        left_col.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        # Hardware Card
        hw_card = self._create_card(left_col, "SYSTEM TELEMETRY")
        
        # CPU
        self.cpu_lbl = tk.Label(hw_card, text="CPU: 0%", font=("Segoe UI", 9, "bold"), fg="#e2e8f0", bg="#111827")
        self.cpu_lbl.pack(anchor="w", padx=12, pady=(6, 2))
        self.cpu_bar = ttk.Progressbar(hw_card, length=280, mode="determinate")
        self.cpu_bar.pack(padx=12, pady=(0, 8))

        # RAM
        self.ram_lbl = tk.Label(hw_card, text="RAM: 0%", font=("Segoe UI", 9, "bold"), fg="#e2e8f0", bg="#111827")
        self.ram_lbl.pack(anchor="w", padx=12, pady=(0, 2))
        self.ram_bar = ttk.Progressbar(hw_card, length=280, mode="determinate")
        self.ram_bar.pack(padx=12, pady=(0, 8))

        # Battery
        self.bat_lbl = tk.Label(hw_card, text="Battery: Detecting...", font=("Segoe UI", 9), fg="#94a3b8", bg="#111827")
        self.bat_lbl.pack(anchor="w", padx=12, pady=(0, 10))

        # Ongoing Tasks Card
        task_card = self._create_card(left_col, "PERSISTENT PROJECT MEMORY")
        self.task_box = tk.Text(
            task_card,
            bg="#0f172a",
            fg="#38bdf8",
            font=("Consolas", 9),
            height=9,
            wrap=tk.WORD,
            bd=0,
            padx=8,
            pady=8
        )
        self.task_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Right Column: Memory Facts & Live Audit Logs
        right_col = tk.Frame(main_frame, bg="#0b0f19")
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Semantic Memory Card
        mem_card = self._create_card(right_col, "LONG-TERM SEMANTIC MEMORY")
        self.mem_box = tk.Text(
            mem_card,
            bg="#0f172a",
            fg="#a7f3d0",
            font=("Consolas", 9),
            height=7,
            wrap=tk.WORD,
            bd=0,
            padx=8,
            pady=8
        )
        self.mem_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Live Audit & Agent Log Card
        log_card = self._create_card(right_col, "LIVE AGENT ACTIVITY & AUDIT STREAM")
        self.log_box = scrolledtext.ScrolledText(
            log_card,
            bg="#020617",
            fg="#e2e8f0",
            font=("Consolas", 9),
            height=12,
            bd=0,
            padx=8,
            pady=8
        )
        self.log_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def _create_card(self, parent, title_text):
        card = tk.Frame(parent, bg="#111827", bd=1, relief=tk.SOLID, highlightbackground="#1e293b", highlightthickness=1)
        card.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        title = tk.Label(
            card,
            text=title_text,
            font=("Consolas", 9, "bold"),
            fg="#64748b",
            bg="#111827",
            padx=10,
            pady=6
        )
        title.pack(anchor="w")
        return card

    def _update_telemetry(self):
        try:
            # CPU
            cpu = psutil.cpu_percent(interval=None)
            self.cpu_bar["value"] = cpu
            self.cpu_lbl.config(text=f"CPU Usage: {cpu:.1f}%")

            # RAM
            ram = psutil.virtual_memory()
            self.ram_bar["value"] = ram.percent
            used_gb = ram.used / (1024 ** 3)
            total_gb = ram.total / (1024 ** 3)
            self.ram_lbl.config(text=f"RAM: {ram.percent:.1f}% ({used_gb:.1f}/{total_gb:.1f} GB)")

            # Battery
            bat = psutil.sensors_battery()
            if bat:
                status = "Charging" if bat.power_plugged else "Discharging"
                self.bat_lbl.config(text=f"Battery: {bat.percent}% ({status})")
            else:
                self.bat_lbl.config(text="Battery: Direct AC Power")

            # Load Memory Facts
            if os.path.exists("memory/semantic_memory.json"):
                with open("memory/semantic_memory.json", "r", encoding="utf-8") as f:
                    mem_data = json.load(f)
                lines = []
                for cat, items in mem_data.items():
                    if isinstance(items, dict):
                        for k, v in items.items():
                            val = v.get("value", v) if isinstance(v, dict) else v
                            lines.append(f"• [{cat}] {k} → {val}")
                self.mem_box.delete("1.0", tk.END)
                self.mem_box.insert(tk.END, "\n".join(lines[:12]) if lines else "No memory facts saved yet.")

            # Load Task Memory
            if os.path.exists("memory/task_memory.json"):
                with open("memory/task_memory.json", "r", encoding="utf-8") as f:
                    task_data = json.load(f)
                t_lines = []
                for k, t in task_data.get("tasks", {}).items():
                    title = t.get("title", k)
                    last_a = t.get("last_action", "In progress")
                    next_s = t.get("next_step", "None")
                    t_lines.append(f"▶ {title}\n  Last: {last_a}\n  Next: {next_s}\n")
                self.task_box.delete("1.0", tk.END)
                self.task_box.insert(tk.END, "\n".join(t_lines) if t_lines else "No active project states.")

            # Read Agent Log
            if os.path.exists("logs/agent.log"):
                with open("logs/agent.log", "r", encoding="utf-8") as f:
                    log_lines = f.readlines()
                self.log_box.delete("1.0", tk.END)
                self.log_box.insert(tk.END, "".join(log_lines[-25:]))
                self.log_box.see(tk.END)

        except Exception as e:
            pass

        # Schedule next update in 1 second
        self.root.after(1000, self._update_telemetry)

    def _start_telemetry_loop(self):
        self.root.after(200, self._update_telemetry)


if __name__ == "__main__":
    root = tk.Tk()
    app = JarvisDashboard(root)
    root.mainloop()
