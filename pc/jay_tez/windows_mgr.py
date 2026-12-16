"""Window management: switch, snap, minimize/maximize, desktop, virtual desktop.

Har action ek key-combo plan hai; dry_run=True (default) par sirf plan milta
hai. Asal keys sirf Windows par bheji jati hain (pyautogui agar maujood ho,
warna ctypes keybd_event). Linux par import/tests hamesha pass hote hain.
"""
from __future__ import annotations

import sys

IS_WINDOWS = sys.platform.startswith("win")

# action naam -> key combo (pyautogui style naam)
KEY_COMBOS: dict[str, list[str]] = {
    "switch_window": ["alt", "tab"],
    "switch_window_back": ["alt", "shift", "tab"],
    "snap_left": ["winleft", "left"],
    "snap_right": ["winleft", "right"],
    "minimize": ["winleft", "down"],
    "maximize": ["winleft", "up"],
    "restore": ["winleft", "down"],  # maximized window par win+down restore karta hai
    "show_desktop": ["winleft", "d"],
    "task_view": ["winleft", "tab"],
    "virtual_desktop_next": ["ctrl", "winleft", "right"],
    "virtual_desktop_prev": ["ctrl", "winleft", "left"],
    "virtual_desktop_new": ["ctrl", "winleft", "d"],
    "close_window": ["alt", "f4"],
    "lock_pc": ["winleft", "l"],
    "open_run": ["winleft", "r"],
    "open_search": ["winleft", "s"],
    "open_explorer": ["winleft", "e"],
    "open_settings": ["winleft", "i"],
    "open_task_manager": ["ctrl", "shift", "esc"],
    "clipboard_history": ["winleft", "v"],
    "emoji_panel": ["winleft", "."],
    "dictation": ["winleft", "h"],
    "project_screen": ["winleft", "p"],
    "quick_settings": ["winleft", "a"],
    "notifications": ["winleft", "n"],
    "widgets": ["winleft", "w"],
    "snap_layouts": ["winleft", "z"],
    "game_bar": ["winleft", "g"],
    "magnifier": ["winleft", "+"],
}

_MESSAGES = {
    "switch_window": "Agli window par ja raha hoon",
    "snap_left": "Window left side chipka di",
    "snap_right": "Window right side chipka di",
    "minimize": "Window chhoti kar di",
    "maximize": "Window bari kar di",
    "restore": "Window wapas normal kar di",
    "show_desktop": "Desktop dikha diya",
    "task_view": "Saari windows dikha di",
    "virtual_desktop_next": "Agla desktop",
    "virtual_desktop_prev": "Pichla desktop",
    "virtual_desktop_new": "Naya desktop bana diya",
    "close_window": "Window band kar di",
    "lock_pc": "PC lock kar diya",
}


def _send_keys(keys: list[str]) -> bool:
    """Windows par keys bhejo. pyautogui pehle, warna ctypes. True = bhej di."""
    if not IS_WINDOWS:
        return False
    try:
        import pyautogui  # optional, sirf Windows install mein hota hai
        pyautogui.hotkey(*keys)
        return True
    except Exception:
        pass
    try:
        import ctypes
        vk = {"alt": 0x12, "tab": 0x09, "shift": 0x10, "ctrl": 0x11,
              "winleft": 0x5B, "left": 0x25, "right": 0x27, "up": 0x26,
              "down": 0x28, "f4": 0x73, "esc": 0x1B, "d": 0x44, "l": 0x4C,
              "r": 0x52, "s": 0x53, "e": 0x45, "i": 0x49, "v": 0x56,
              "h": 0x48, "p": 0x50, "a": 0x41, "n": 0x4E, "w": 0x57,
              "z": 0x5A, "g": 0x47, ".": 0xBE, "+": 0xBB}
        codes = [vk[k] for k in keys if k in vk]
        if len(codes) != len(keys):
            return False
        for code in codes:
            ctypes.windll.user32.keybd_event(code, 0, 0, 0)
        for code in reversed(codes):
            ctypes.windll.user32.keybd_event(code, 0, 2, 0)  # KEYEVENTF_KEYUP
        return True
    except Exception:
        return False


def window_action(action: str, dry_run: bool = True) -> dict:
    """Koi bhi window action naam se chalao (KEY_COMBOS ki keys)."""
    key = (action or "").strip().lower().replace(" ", "_").replace("-", "_")
    if key not in KEY_COMBOS:
        return {"ok": False, "action": key, "dry_run": dry_run,
                "message": f"'{action}' window action nahi hai",
                "available": sorted(KEY_COMBOS)}
    keys = KEY_COMBOS[key]
    plan = {"ok": True, "action": key, "keys": list(keys), "dry_run": dry_run,
            "message": _MESSAGES.get(key, key.replace("_", " "))}
    if dry_run:
        return plan
    if not IS_WINDOWS:
        return {**plan, "ok": False, "message": "Window control sirf Windows par chalta hai"}
    if not _send_keys(keys):
        return {**plan, "ok": False, "message": "Keys nahi bheji ja sakin"}
    return plan


# Asaan naam wale wrappers (voice parser inhi ko bulayega)
def switch_window(dry_run: bool = True) -> dict:
    return window_action("switch_window", dry_run)


def snap_left(dry_run: bool = True) -> dict:
    return window_action("snap_left", dry_run)


def snap_right(dry_run: bool = True) -> dict:
    return window_action("snap_right", dry_run)


def minimize(dry_run: bool = True) -> dict:
    return window_action("minimize", dry_run)


def maximize(dry_run: bool = True) -> dict:
    return window_action("maximize", dry_run)


def restore(dry_run: bool = True) -> dict:
    return window_action("restore", dry_run)


def show_desktop(dry_run: bool = True) -> dict:
    return window_action("show_desktop", dry_run)


def virtual_desktop(direction: str = "next", dry_run: bool = True) -> dict:
    """direction: next | prev | new"""
    mapping = {"next": "virtual_desktop_next", "agla": "virtual_desktop_next",
               "right": "virtual_desktop_next", "prev": "virtual_desktop_prev",
               "previous": "virtual_desktop_prev", "pichla": "virtual_desktop_prev",
               "left": "virtual_desktop_prev", "new": "virtual_desktop_new",
               "naya": "virtual_desktop_new"}
    action = mapping.get((direction or "next").strip().lower())
    if not action:
        return {"ok": False, "action": "virtual_desktop", "dry_run": dry_run,
                "message": f"'{direction}' samajh nahi aaya (next/prev/new)"}
    return window_action(action, dry_run)


def list_windows() -> list[dict]:
    """Khuli windows ke title. Sirf Windows; baaki jagah khaali list."""
    if not IS_WINDOWS:
        return []
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        results: list[dict] = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _callback(hwnd, _lparam):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    title = buf.value.strip()
                    if title:
                        results.append({"hwnd": int(hwnd), "title": title})
            return True

        user32.EnumWindows(_callback, 0)
        return results
    except Exception:
        return []
