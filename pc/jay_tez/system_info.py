"""PC info: CPU, RAM, disk, battery, uptime, IP — sirf stdlib, har jagah guard.

Windows par ctypes se RAM/battery/uptime milta hai; Linux par /proc aur /sys
se (tests yahin chalte hain). Jo cheez na mile wo None rehti hai, crash nahi.
Report Roman Urdu mein banti hai taake voice se sunai ja sake.
"""
from __future__ import annotations

import os
import platform
import shutil
import socket
import sys
import time
from pathlib import Path

IS_WINDOWS = sys.platform.startswith("win")
_BOOT_FALLBACK = time.time()


def _gb(num_bytes: float) -> float:
    return round(num_bytes / (1024 ** 3), 1)


def cpu_info() -> dict:
    info = {"name": platform.processor() or platform.machine() or "maloom nahi",
            "cores": os.cpu_count() or 0, "load_percent": None}
    try:
        load1 = os.getloadavg()[0]  # Linux/macOS; Windows par AttributeError
        if info["cores"]:
            info["load_percent"] = min(100, round(load1 / info["cores"] * 100))
    except (AttributeError, OSError):
        pass
    return info


def ram_info() -> dict:
    """{total_gb, used_gb, free_gb, used_percent} — na mile to sab None."""
    total = available = None
    if IS_WINDOWS:
        try:
            import ctypes

            class MemoryStatus(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong),
                            ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            status = MemoryStatus()
            status.dwLength = ctypes.sizeof(MemoryStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                total = status.ullTotalPhys
                available = status.ullAvailPhys
        except Exception:
            pass
    else:
        try:
            meminfo = {}
            for line in Path("/proc/meminfo").read_text().splitlines():
                key, _, rest = line.partition(":")
                meminfo[key.strip()] = int(rest.strip().split()[0]) * 1024
            total = meminfo.get("MemTotal")
            available = meminfo.get("MemAvailable", meminfo.get("MemFree"))
        except (OSError, ValueError, IndexError):
            pass
    if not total:
        return {"total_gb": None, "used_gb": None, "free_gb": None, "used_percent": None}
    used = total - (available or 0)
    return {"total_gb": _gb(total), "used_gb": _gb(used),
            "free_gb": _gb(available or 0),
            "used_percent": round(used / total * 100)}


def disk_info(path: str | Path | None = None) -> dict:
    target = str(path) if path else ("C:\\" if IS_WINDOWS else "/")
    try:
        usage = shutil.disk_usage(target)
    except OSError:
        return {"path": target, "total_gb": None, "used_gb": None,
                "free_gb": None, "used_percent": None}
    return {"path": target, "total_gb": _gb(usage.total),
            "used_gb": _gb(usage.used), "free_gb": _gb(usage.free),
            "used_percent": round(usage.used / usage.total * 100) if usage.total else None}


def all_disks() -> list[dict]:
    """Windows par C:, D:, ... jo maujood hon; warna sirf root disk."""
    if not IS_WINDOWS:
        return [disk_info("/")]
    disks = []
    for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
        root = f"{letter}:\\"
        if os.path.exists(root):
            disks.append(disk_info(root))
    return disks or [disk_info()]


def battery_info() -> dict:
    """{percent, charging, present} — desktop par present=False."""
    if IS_WINDOWS:
        try:
            import ctypes

            class PowerStatus(ctypes.Structure):
                _fields_ = [("ACLineStatus", ctypes.c_ubyte),
                            ("BatteryFlag", ctypes.c_ubyte),
                            ("BatteryLifePercent", ctypes.c_ubyte),
                            ("SystemStatusFlag", ctypes.c_ubyte),
                            ("BatteryLifeTime", ctypes.c_ulong),
                            ("BatteryFullLifeTime", ctypes.c_ulong)]

            status = PowerStatus()
            if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
                percent = status.BatteryLifePercent
                if percent == 255 or status.BatteryFlag == 128:  # maloom nahi / battery nahi
                    return {"percent": None, "charging": status.ACLineStatus == 1,
                            "present": False}
                return {"percent": int(percent),
                        "charging": status.ACLineStatus == 1, "present": True}
        except Exception:
            pass
        return {"percent": None, "charging": None, "present": False}
    # Linux: /sys/class/power_supply/BAT*
    try:
        for supply in sorted(Path("/sys/class/power_supply").glob("BAT*")):
            capacity = (supply / "capacity").read_text().strip()
            status = (supply / "status").read_text().strip().lower()
            return {"percent": int(capacity), "charging": status == "charging",
                    "present": True}
    except (OSError, ValueError):
        pass
    return {"percent": None, "charging": None, "present": False}


def uptime_seconds() -> float | None:
    if IS_WINDOWS:
        try:
            import ctypes
            return ctypes.windll.kernel32.GetTickCount64() / 1000.0
        except Exception:
            return None
    try:
        return float(Path("/proc/uptime").read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return time.time() - _BOOT_FALLBACK


def format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "maloom nahi"
    total = int(seconds)
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    parts = []
    if days:
        parts.append(f"{days} din")
    if hours:
        parts.append(f"{hours} ghantay")
    parts.append(f"{minutes} minute")
    return " ".join(parts)


def local_ip() -> str | None:
    """LAN IP (koi data bahar nahi jata, sirf socket ka rasta dekha jata hai)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return None
    finally:
        sock.close()


def pc_info() -> dict:
    return {
        "os": f"{platform.system()} {platform.release()}".strip(),
        "hostname": platform.node(),
        "cpu": cpu_info(),
        "ram": ram_info(),
        "disks": all_disks(),
        "battery": battery_info(),
        "uptime_seconds": uptime_seconds(),
        "ip": local_ip(),
    }


def disk_report() -> str:
    lines = []
    for disk in all_disks():
        if disk["total_gb"] is None:
            lines.append(f"{disk['path']} ki maloomat nahi mili")
        else:
            lines.append(
                f"{disk['path']} mein kul {disk['total_gb']} GB hai, "
                f"{disk['used_gb']} GB bhara hai ({disk['used_percent']}%), "
                f"{disk['free_gb']} GB khaali hai")
    return " ".join(lines) + ("." if lines else "")


def report_roman_urdu(info: dict | None = None) -> str:
    """Poori PC report Roman Urdu mein, voice se sunane ke liye."""
    data = info if info is not None else pc_info()
    cpu, ram, battery = data["cpu"], data["ram"], data["battery"]
    lines = [f"Ye {data['os']} hai, PC ka naam {data['hostname'] or 'maloom nahi'} hai."]
    cpu_line = f"CPU {cpu['cores']} cores ka hai"
    if cpu.get("load_percent") is not None:
        cpu_line += f", abhi {cpu['load_percent']}% load hai"
    lines.append(cpu_line + ".")
    if ram["total_gb"] is not None:
        lines.append(f"RAM kul {ram['total_gb']} GB hai, {ram['used_gb']} GB "
                     f"istemal ho rahi hai ({ram['used_percent']}%), "
                     f"{ram['free_gb']} GB khaali hai.")
    lines.append(disk_report() if info is None else _disk_lines(data["disks"]))
    if battery.get("present") and battery.get("percent") is not None:
        halat = "charge ho rahi hai" if battery.get("charging") else "battery par chal raha hai"
        lines.append(f"Battery {battery['percent']}% hai, {halat}.")
    lines.append(f"PC {format_duration(data['uptime_seconds'])} se chal raha hai.")
    if data.get("ip"):
        lines.append(f"IP address {data['ip']} hai.")
    return " ".join(line for line in lines if line)


def _disk_lines(disks: list[dict]) -> str:
    parts = []
    for disk in disks:
        if disk["total_gb"] is None:
            continue
        parts.append(f"{disk['path']} mein {disk['free_gb']} GB khaali hai "
                     f"kul {disk['total_gb']} GB mein se")
    return (". ".join(parts) + ".") if parts else ""
