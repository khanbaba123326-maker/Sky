"""Executor. Fast path order for clicking:
1. Windows UI Automation: find control by name, invoke it. (no screenshot)
2. OCR fallback on a screenshot, only if UIA finds nothing.
pyautogui is used only for keys/typing/scroll/mouse fallback.
All imports are lazy so the parser/CLI dry-run works anywhere.
"""
from __future__ import annotations
import os, subprocess, sys, time, urllib.parse, webbrowser
from .parser import Action

class Executor:
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self._gui = None

    @property
    def gui(self):
        if self._gui is None:
            import pyautogui
            pyautogui.FAILSAFE = True   # mouse to top-left corner = emergency stop
            pyautogui.PAUSE = 0
            self._gui = pyautogui
        return self._gui

    def run(self, a: Action) -> str:
        if a.kind == "stop":
            return "ruk gaya"
        if a.kind == "unknown":
            return f"samajh nahi aaya: {a.target!r} (vision fallback yahan lagega)"
        if self.dry_run:
            return f"[dry-run] {a.kind} -> {a.target} {a.extra}"
        return getattr(self, "_do_" + a.kind)(a)

    # --- actions ---------------------------------------------------------
    def _do_open_app(self, a: Action) -> str:
        if a.target.endswith(":"):            # ms-settings:, whatsapp: ...
            os.startfile(a.target)            # noqa: S606 (Windows only)
        else:
            subprocess.Popen(a.target, shell=True)
        return f"{a.extra.get('name', a.target)} khul raha hai"

    def _do_open_url(self, a: Action) -> str:
        webbrowser.open(a.target)
        return f"{a.target} khul raha hai"

    def _do_search(self, a: Action) -> str:
        q = urllib.parse.quote_plus(a.target)
        url = (f"https://www.youtube.com/results?search_query={q}"
               if a.extra.get("engine") == "youtube"
               else f"https://www.google.com/search?q={q}")
        webbrowser.open(url)
        return f"search: {a.target}"

    def _do_type(self, a: Action) -> str:
        self.gui.typewrite(a.target, interval=0)
        return f"likh diya: {a.target}"

    def _do_key(self, a: Action) -> str:
        parts = a.target.split("+")
        if len(parts) == 1:
            self.gui.press(parts[0])
        else:
            self.gui.hotkey(*parts)
        return f"key: {a.target}"

    def _do_scroll(self, a: Action) -> str:
        amt = a.extra.get("amount", 600)
        self.gui.scroll(-amt if a.target == "down" else amt)
        return f"scroll {a.target}"

    def _do_system(self, a: Action) -> str:
        if a.target == "screenshot":
            path = os.path.join(os.path.expanduser("~"), "Pictures",
                                f"jay-{int(time.time())}.png")
            self.gui.screenshot(path)
            return f"screenshot: {path}"
        return "unknown system action"

    def _do_click_text(self, a: Action) -> str:
        # 1) UI Automation direct invoke -- the fast path
        try:
            from pywinauto import Desktop
            for win in Desktop(backend="uia").windows():
                try:
                    ctrl = win.child_window(title_re=f"(?i).*{a.target}.*")
                    if ctrl.exists(timeout=0.3):
                        try:
                            ctrl.invoke()
                        except Exception:
                            ctrl.click_input()
                        return f"click (UIA): {a.target}"
                except Exception:
                    continue
        except ImportError:
            pass
        # 2) OCR fallback
        pos = self._ocr_find(a.target)
        if pos:
            self.gui.click(*pos)
            return f"click (OCR): {a.target} @ {pos}"
        return f"screen par '{a.target}' nahi mila"

    # --- bara system handlers (lazy imports, modules alag hain) ----------
    def _do_repeat(self, a: Action) -> str:
        from .memory import CommandMemory
        last = CommandMemory().last_command()
        if not last:
            return "pehle koi command nahi hai"
        from .parser import parse
        return self.run(parse(last))

    def _do_reminder(self, a: Action) -> str:
        from .scheduler import Scheduler
        Scheduler().add_in(a.extra.get("seconds", 60), a.target)
        return f"reminder lag gaya: {a.target}"

    def _do_macro(self, a: Action) -> str:
        from .macros import MacroStore
        from .parser import parse
        cmds = MacroStore().get(a.target)
        if not cmds:
            return f"macro '{a.target}' nahi mila"
        return " | ".join(self.run(parse(c)) for c in cmds)

    def _do_open_folder(self, a: Action) -> str:
        from .files_ops import open_folder
        r = open_folder(a.target, dry_run=self.dry_run)
        return r.get('message', str(r)) if isinstance(r, dict) else str(r)

    def _do_find_file(self, a: Action) -> str:
        from .files_ops import search_files
        found = [str(x.get('path', x)) if isinstance(x, dict) else str(x) for x in search_files(a.target)]
        return ("mila: " + ", ".join(found[:5])) if found else "file nahi mili"

    def _do_window(self, a: Action) -> str:
        from .windows_mgr import window_action
        name = {"switch": "switch_window"}.get(a.target, a.target)
        r = window_action(name, dry_run=self.dry_run)
        return r.get('message', str(r)) if isinstance(r, dict) else str(r)

    def _do_media(self, a: Action) -> str:
        from . import media
        if a.target == "volume":
            r = media.set_volume_percent(a.extra.get("percent", 50), dry_run=self.dry_run)
        elif a.target == "next":
            r = media.next_track(dry_run=self.dry_run)
        elif a.target == "previous":
            r = media.previous_track(dry_run=self.dry_run)
        else:
            r = media.play_pause(dry_run=self.dry_run)
        return r.get('message', str(r)) if isinstance(r, dict) else str(r)

    def _do_info(self, a: Action) -> str:
        if a.target == "time":
            return time.strftime("%I:%M %p, %d %B %Y")
        from .system_info import report_roman_urdu
        return report_roman_urdu()

    def _do_danger(self, a: Action) -> str:
        # Safety: bina confirmation kabhi nahi. Executor khud shutdown nahi karta;
        # GUI/CLI confirmation ke baad hi aage barhta hai.
        return f"CONFIRM chahiye: {a.target} — pehle haan bolo"

    def _ocr_find(self, text: str):
        try:
            import pytesseract
            from PIL import ImageGrab
        except ImportError:
            return None
        img = ImageGrab.grab()
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        for i, word in enumerate(data["text"]):
            if text.lower() in word.lower() and int(data["conf"][i]) > 40:
                return (data["left"][i] + data["width"][i] // 2,
                        data["top"][i] + data["height"][i] // 2)
        return None
