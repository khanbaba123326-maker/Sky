"""Tkinter control panel — JAY PC TEZ ka chehra.

Bara mic button, command likhne ki jagah, macros ke button, history list
aur status line. Sirf stdlib (tkinter Python ke saath aata hai).

Import guard: tkinter na ho ya display na ho to bhi ye file import ho
jati hai — GUI sirf main() chalane par khulti hai. Isi liye tests bina
screen ke isay import kar sakte hain.

Chalao:  python -m jay_tez.gui        (ya python jay_tez/gui.py)
"""
from __future__ import annotations

import threading
from typing import Callable, List, Optional, Tuple

try:  # GUI optional hai; na mile to bhi import fail nahi hoga
    import tkinter as tk
    from tkinter import ttk
except Exception:  # pragma: no cover - bina tkinter wali machine
    tk = None
    ttk = None

# Macros: (button par likha, chalane wala command). Command wahi hai jo
# bol kar bhi keh sakte ho — button bas shortcut hai.
MACROS: List[Tuple[str, str]] = [
    ("Chrome kholo", "chrome kholo"),
    ("YouTube kholo", "youtube kholo"),
    ("WhatsApp kholo", "whatsapp kholo"),
    ("Notepad kholo", "notepad kholo"),
    ("Files kholo", "file explorer kholo"),
    ("Screenshot", "screenshot"),
    ("Awaz barhao", "volume up"),
    ("Awaz kam karo", "volume down"),
    ("Mute", "mute"),
    ("Naya tab", "new tab"),
    ("Refresh", "refresh"),
    ("Window band karo", "window band karo"),
]


class History:
    """Chalaye gaye commands ki yaad (GUI se alag, test ho sakti hai)."""

    def __init__(self, max_items: int = 100):
        self.max_items = max_items
        self.items: List[Tuple[str, str]] = []  # (command, jawab)

    def add(self, command: str, result: str) -> None:
        self.items.append((command, result))
        del self.items[:-self.max_items]

    def clear(self) -> None:
        self.items.clear()

    def lines(self) -> List[str]:
        return [f"{cmd}  ->  {res}" for cmd, res in self.items]


def execute_text(text: str, dry_run: bool = False) -> str:
    """Ek command chalao: pehle plugin, phir reminder, phir parser+executor.
    Imports andar hain taake GUI import halka aur guard-shuda rahe."""
    text = (text or "").strip()
    if not text:
        return "kuch likha nahi"

    # 1) Plugin command? (salaam waghera)
    try:
        from .plugins import default_registry, load_plugins
        registry = default_registry()
        if not registry.commands:
            load_plugins(registry=registry)
        answer = registry.dispatch(text)
        if answer:
            return answer
    except Exception:
        pass

    # 2) Reminder wali baat?
    try:
        from .scheduler import Scheduler, default_schedule_path, parse_reminder
        if parse_reminder(text) is not None:
            reminder = Scheduler(default_schedule_path()).add_from_text(text)
            if reminder is not None:
                return f"reminder lag gaya: {reminder.text} ({reminder.due_human()})"
    except Exception:
        pass

    # 3) Asal command: parser -> executor
    from .executor import Executor
    from .parser import parse
    return Executor(dry_run=dry_run).run(parse(text))


class ControlPanel:
    """Asal window. Sirf main() banata hai; import par kuch nahi khulta."""

    def __init__(self, root, dry_run: bool = False,
                 on_command: Optional[Callable[[str], str]] = None):
        self.root = root
        self.history = History()
        self.on_command = on_command or (
            lambda text: execute_text(text, dry_run=self.dry_run.get()))
        self._listening = False
        self._build(dry_run)

    # -- shakl ---------------------------------------------------------------
    def _build(self, dry_run: bool) -> None:
        root = self.root
        root.title("JAY PC TEZ — bolne se PC chalao")
        root.minsize(520, 640)

        tk.Label(root, text="JAY PC TEZ", font=("Segoe UI", 22, "bold")).pack(pady=(14, 2))
        self.status = tk.Label(root, text="Tayyar hai — bolo ya likho",
                               font=("Segoe UI", 11))
        self.status.pack(pady=(0, 10))

        # Bara mic button
        self.mic_button = tk.Button(
            root, text="MIC\nBolo", font=("Segoe UI", 20, "bold"),
            width=14, height=3, command=self.toggle_listen)
        self.mic_button.pack(pady=6)

        # Command likhne ki jagah
        row = tk.Frame(root)
        row.pack(fill="x", padx=16, pady=10)
        self.entry = tk.Entry(row, font=("Segoe UI", 13))
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda _e: self.run_from_entry())
        tk.Button(row, text="Chalao", font=("Segoe UI", 12, "bold"),
                  command=self.run_from_entry).pack(side="left", padx=(8, 0))

        self.dry_run = tk.BooleanVar(value=dry_run)
        tk.Checkbutton(root, text="Dry-run (sirf dikhao, asal mein mat chalao)",
                       variable=self.dry_run).pack()

        # Macros
        tk.Label(root, text="Macros — ek click mein kaam",
                 font=("Segoe UI", 12, "bold")).pack(pady=(12, 4))
        grid = tk.Frame(root)
        grid.pack(padx=16)
        for i, (label, command) in enumerate(MACROS):
            tk.Button(grid, text=label, width=20,
                      command=lambda c=command: self.run_command(c)
                      ).grid(row=i // 3, column=i % 3, padx=4, pady=4)

        # History
        tk.Label(root, text="History", font=("Segoe UI", 12, "bold")).pack(pady=(12, 4))
        self.history_box = tk.Listbox(root, height=8, font=("Consolas", 10))
        self.history_box.pack(fill="both", expand=True, padx=16)
        tk.Button(root, text="History saaf karo",
                  command=self.clear_history).pack(pady=8)

    # -- kaam ------------------------------------------------------------------
    def set_status(self, text: str) -> None:
        self.status.config(text=text)

    def run_from_entry(self) -> None:
        text = self.entry.get().strip()
        if text:
            self.entry.delete(0, "end")
            self.run_command(text)

    def run_command(self, text: str) -> str:
        self.set_status(f"Chal raha hai: {text}")
        try:
            result = self.on_command(text)
        except Exception as exc:
            result = f"ghalti: {exc}"
        self.history.add(text, result)
        self.history_box.insert("end", f"{text}  ->  {result}")
        self.history_box.see("end")
        self.set_status(result)
        self._speak(result)
        return result

    def clear_history(self) -> None:
        self.history.clear()
        self.history_box.delete(0, "end")

    def _speak(self, text: str) -> None:
        try:
            from .tts import speak
            speak(text)
        except Exception:
            pass  # awaz na ho to GUI phir bhi chale

    # -- mic -------------------------------------------------------------------
    def toggle_listen(self) -> None:
        if self._listening:
            self.set_status("Sunna pehle se chal raha hai (Ctrl+C se band hota hai)")
            return
        self._listening = True
        self.mic_button.config(text="SUN RAHA\nHOON...")
        self.set_status("Sun raha hoon — bolo, masalan: chrome kholo")
        threading.Thread(target=self._listen_worker, daemon=True).start()

    def _listen_worker(self) -> None:
        try:
            from .voice import listen

            def on_command(text: str) -> None:
                # GUI thread par wapas aa kar chalao (tkinter ka usool)
                self.root.after(0, self.run_command, text)

            listen(on_command)
        except SystemExit as exc:  # model nahi mila waghera
            self.root.after(0, self.set_status, str(exc))
        except Exception as exc:
            self.root.after(0, self.set_status,
                            f"mic nahi chala: {exc} — likh kar command do")
        finally:
            self._listening = False
            self.root.after(0, lambda: self.mic_button.config(text="MIC\nBolo"))


def main(argv=None) -> int:
    if tk is None:
        print("Tkinter nahi mila — GUI nahi khul sakti. "
              "Command line use karo: python main.py --text \"chrome kholo\"")
        return 2
    dry_run = bool(argv and "--dry-run" in argv)
    try:
        root = tk.Tk()
    except Exception as exc:  # display nahi hai
        print(f"GUI nahi khul saki ({exc}). "
              "Command line use karo: python main.py --text \"chrome kholo\"")
        return 2
    ControlPanel(root, dry_run=dry_run)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
