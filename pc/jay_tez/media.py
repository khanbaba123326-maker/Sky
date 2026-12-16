"""Media control: play/pause, next/prev, volume, mute, brightness, screenshot.

Keys sirf Windows par jati hain (guard + dry_run default). Volume % set karna
Windows par media keys se hota hai: har press ~2% badalta hai, is liye plan
mein steps gin kar diye jate hain. Brightness WMI (PowerShell) se, guard ke saath.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

IS_WINDOWS = sys.platform.startswith("win")

MEDIA_KEYS: dict[str, str] = {
    "play_pause": "playpause",
    "play": "playpause",
    "pause": "playpause",
    "next": "nexttrack",
    "previous": "prevtrack",
    "prev": "prevtrack",
    "stop": "stop",
    "volume_up": "volumeup",
    "volume_down": "volumedown",
    "mute": "volumemute",
    "unmute": "volumemute",
}

_MESSAGES = {
    "play_pause": "Play/pause kar diya",
    "next": "Agla gana/video",
    "previous": "Pichla gana/video",
    "mute": "Awaz band kar di",
    "volume_up": "Awaz barha di",
    "volume_down": "Awaz kam kar di",
}


def _press_key(key: str, times: int = 1) -> bool:
    if not IS_WINDOWS:
        return False
    try:
        import pyautogui  # optional, sirf Windows install mein
        for _ in range(max(1, times)):
            pyautogui.press(key)
        return True
    except Exception:
        pass
    try:
        import ctypes
        vk = {"playpause": 0xB3, "nexttrack": 0xB0, "prevtrack": 0xB1,
              "stop": 0xB2, "volumeup": 0xAF, "volumedown": 0xAE,
              "volumemute": 0xAD}
        code = vk.get(key)
        if code is None:
            return False
        for _ in range(max(1, times)):
            ctypes.windll.user32.keybd_event(code, 0, 0, 0)
            ctypes.windll.user32.keybd_event(code, 0, 2, 0)
        return True
    except Exception:
        return False


def media_action(action: str, dry_run: bool = True, steps: int = 1) -> dict:
    """play_pause / next / previous / volume_up / volume_down / mute ..."""
    key_name = (action or "").strip().lower().replace(" ", "_").replace("-", "_")
    aliases = {"playpause": "play_pause", "next_track": "next",
               "previous_track": "previous", "awaz_barhao": "volume_up",
               "awaz_kam": "volume_down", "awaz_band": "mute"}
    key_name = aliases.get(key_name, key_name)
    if key_name not in MEDIA_KEYS:
        return {"ok": False, "action": key_name, "dry_run": dry_run,
                "message": f"'{action}' media action nahi hai",
                "available": sorted(MEDIA_KEYS)}
    steps = max(1, min(int(steps), 50))
    plan = {"ok": True, "action": key_name, "key": MEDIA_KEYS[key_name],
            "steps": steps, "dry_run": dry_run,
            "message": _MESSAGES.get(key_name, key_name.replace("_", " "))}
    if dry_run:
        return plan
    if not IS_WINDOWS:
        return {**plan, "ok": False, "message": "Media keys sirf Windows par chalti hain"}
    if not _press_key(MEDIA_KEYS[key_name], steps):
        return {**plan, "ok": False, "message": "Media key nahi bheji ja saki"}
    return plan


def play_pause(dry_run: bool = True) -> dict:
    return media_action("play_pause", dry_run)


def next_track(dry_run: bool = True) -> dict:
    return media_action("next", dry_run)


def previous_track(dry_run: bool = True) -> dict:
    return media_action("previous", dry_run)


def mute(dry_run: bool = True) -> dict:
    return media_action("mute", dry_run)


def volume_up(steps: int = 5, dry_run: bool = True) -> dict:
    """Har step ~2%: default 5 steps = ~10% zyada."""
    return media_action("volume_up", dry_run, steps=steps)


def volume_down(steps: int = 5, dry_run: bool = True) -> dict:
    return media_action("volume_down", dry_run, steps=steps)


def set_volume_percent(percent: int, dry_run: bool = True) -> dict:
    """Volume takreeban percent par set karo.

    Tareeqa: pehle 50 dafa volume-down (0% pakka), phir percent/2 dafa up.
    Ye Windows media-key wala purana magar bharosay wala tareeqa hai;
    koi extra library nahi chahiye.
    """
    pct = max(0, min(100, int(percent)))
    up_steps = round(pct / 2)
    plan = {"ok": True, "action": "set_volume", "percent": pct,
            "down_steps": 50, "up_steps": up_steps, "dry_run": dry_run,
            "message": f"Awaz {pct}% kar di"}
    if dry_run:
        return plan
    if not IS_WINDOWS:
        return {**plan, "ok": False, "message": "Volume sirf Windows par set hota hai"}
    if not _press_key("volumedown", 50):
        return {**plan, "ok": False, "message": "Volume keys nahi bheji ja sakin"}
    if up_steps:
        _press_key("volumeup", up_steps)
    return plan


def set_brightness_percent(percent: int, dry_run: bool = True) -> dict:
    """Laptop screen brightness WMI se (sirf Windows, external monitor par nahi)."""
    pct = max(0, min(100, int(percent)))
    plan = {"ok": True, "action": "set_brightness", "percent": pct,
            "dry_run": dry_run, "message": f"Brightness {pct}% kar di"}
    if dry_run:
        return plan
    if not IS_WINDOWS:
        return {**plan, "ok": False, "message": "Brightness sirf Windows par set hoti hai"}
    ps = ("(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
          f".WmiSetBrightness(1,{pct})")
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {**plan, "ok": False, "message": f"Brightness nahi badli: {exc}"}
    if result.returncode != 0:
        return {**plan, "ok": False,
                "message": "Brightness nahi badli (shayad external monitor hai)"}
    return plan


def screenshot_folder(home: Path | None = None) -> Path:
    """Windows screenshots yahan jate hain: Pictures/Screenshots."""
    base = Path(home) if home else Path.home()
    return base / "Pictures" / "Screenshots"


def screenshot(dry_run: bool = True, home: Path | None = None) -> dict:
    """Win+PrintScreen: screenshot seedha Pictures/Screenshots mein save hota hai."""
    folder = screenshot_folder(home)
    plan = {"ok": True, "action": "screenshot", "keys": ["winleft", "printscreen"],
            "folder": str(folder), "dry_run": dry_run,
            "message": f"Screenshot le liya, {folder} mein save ho gaya"}
    if dry_run:
        return plan
    if not IS_WINDOWS:
        return {**plan, "ok": False, "message": "Screenshot sirf Windows par hota hai"}
    try:
        import pyautogui
        pyautogui.hotkey("winleft", "printscreen")
        return plan
    except Exception:
        pass
    try:
        import ctypes
        for code in (0x5B, 0x2C):  # Win, PrintScreen
            ctypes.windll.user32.keybd_event(code, 0, 0, 0)
        for code in (0x2C, 0x5B):
            ctypes.windll.user32.keybd_event(code, 0, 2, 0)
        return plan
    except Exception:
        return {**plan, "ok": False, "message": "Screenshot key nahi bheji ja saki"}


def screen_record_note() -> dict:
    """Screen recording ka note: Windows Game Bar (Win+Alt+R) — koi extra app nahi."""
    return {"ok": True, "action": "screen_record", "keys": ["winleft", "alt", "r"],
            "folder": str(Path.home() / "Videos" / "Captures"),
            "message": ("Screen record ke liye Win+Alt+R dabao (Game Bar), "
                        "video Videos/Captures mein save hoti hai. "
                        "Band karne ke liye phir Win+Alt+R.")}
