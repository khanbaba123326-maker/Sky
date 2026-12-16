"""Bol kar jawab (text-to-speech) — JAY PC TEZ.

Windows par asal awaz: pyttsx3 (andar Windows SAPI use karta hai), ya seedha
SAPI (win32com) agar pyttsx3 na ho. Dono na hon to print fallback — system
kabhi rukta nahi, jawab screen par likha aa jata hai.

Queue design: speak() sirf line queue mein daalta hai aur foran wapas aa
jata hai, taake bolna command chalane ko slow na kare. Ek background
thread bari bari bolta hai.

Sirf stdlib core hai; pyttsx3 / win32com optional hain aur guard ke saath
import hote hain, is liye ye file Linux par bhi import + test ho jati hai.
"""
from __future__ import annotations

import queue
import threading
from typing import Callable, Optional

# ---------------------------------------------------------------------------
# Roman Urdu jawab jumlay. {name} jaisi jagah .format se bhari jati hai.
# ---------------------------------------------------------------------------
PHRASES = {
    "ready": "Jay tayyar hai, bolo kya karna hai",
    "listening": "Sun raha hoon, bolo",
    "done": "Ho gaya",
    "opened": "{name} khol diya",
    "opening": "{name} khul raha hai",
    "clicked": "{name} par click kar diya",
    "typed": "Likh diya",
    "searching": "{name} search kar raha hoon",
    "not_understood": "Samajh nahi aaya, zara phir se bolo",
    "not_found": "Screen par {name} nahi mila",
    "stopped": "Ruk gaya",
    "reminder_set": "Theek hai, yaad dila dunga",
    "reminder": "Yaad karo: {name}",
    "error": "Kuch garbar ho gayi, phir koshish karo",
    "salaam": "Wa alaikum assalam",
}


def phrase(key: str, **fmt) -> str:
    """PHRASES se jumla lo; unknown key par key khud wapas (crash nahi)."""
    text = PHRASES.get(key, key)
    if fmt:
        try:
            text = text.format(**fmt)
        except (KeyError, IndexError):
            pass  # adhoora format ho to jumla waisa hi bol do
    return text


def reply_for(kind: str, target: str = "") -> str:
    """Parser ke Action.kind ke hisaab se bolne wala jawab chuno."""
    name = target or "ye"
    table = {
        "open_app": phrase("opened", name=name),
        "open_url": phrase("opened", name=name),
        "click_text": phrase("clicked", name=name),
        "type": phrase("typed"),
        "search": phrase("searching", name=name),
        "scroll": phrase("done"),
        "key": phrase("done"),
        "system": phrase("done"),
        "stop": phrase("stopped"),
        "unknown": phrase("not_understood"),
    }
    return table.get(kind, phrase("done"))


# ---------------------------------------------------------------------------
# Backends — har backend ek callable hai jo text leta hai.
# ---------------------------------------------------------------------------

def _print_backend(text: str) -> None:
    print(f"[JAY] {text}", flush=True)


def _pyttsx3_backend() -> Optional[Callable[[str], None]]:
    """pyttsx3 engine (Windows par SAPI). Na ho to None."""
    try:
        import pyttsx3  # optional, guard ke saath
    except Exception:
        return None
    try:
        engine = pyttsx3.init()
    except Exception:
        return None

    def speak(text: str) -> None:
        engine.say(text)
        engine.runAndWait()

    return speak


def _sapi_backend() -> Optional[Callable[[str], None]]:
    """Seedha Windows SAPI (win32com). Sirf Windows + pywin32 par milega."""
    try:
        import win32com.client  # optional, guard ke saath
    except Exception:
        return None
    try:
        voice = win32com.client.Dispatch("SAPI.SpVoice")
    except Exception:
        return None

    def speak(text: str) -> None:
        voice.Speak(text)

    return speak


def detect_backend() -> "tuple[str, Callable[[str], None]]":
    """Sab se acha available backend chuno: pyttsx3 -> SAPI -> print."""
    backend = _pyttsx3_backend()
    if backend is not None:
        return "pyttsx3 (Windows SAPI)", backend
    backend = _sapi_backend()
    if backend is not None:
        return "Windows SAPI", backend
    return "print", _print_backend


# ---------------------------------------------------------------------------
# Speaker — queue + background thread
# ---------------------------------------------------------------------------

class Speaker:
    """Queue wala bolne wala. speak() rukta nahi, thread bolta rehta hai.

    backend: test ke liye apna callable de sakte ho (masalan list.append).
    enabled=False ho to speak() khamoshi se ignore ho jata hai.
    """

    def __init__(self, backend: Optional[Callable[[str], None]] = None,
                 enabled: bool = True, autostart: bool = True):
        if backend is None:
            self.backend_name, backend = detect_backend()
        else:
            self.backend_name = getattr(backend, "__name__", "custom")
        self._backend = backend
        self.enabled = enabled
        self._queue: "queue.Queue[Optional[str]]" = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        self._closed = False
        self.last_error: Optional[Exception] = None
        if autostart:
            self.start()

    # -- thread -------------------------------------------------------------
    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._closed = False
        self._thread = threading.Thread(
            target=self._worker, name="jay-tts", daemon=True)
        self._thread.start()

    def _worker(self) -> None:
        while True:
            text = self._queue.get()
            try:
                if text is None:  # band honay ka signal
                    return
                try:
                    self._backend(text)
                except Exception as exc:  # awaz fail ho to print par aa jao
                    self.last_error = exc
                    _print_backend(text)
            finally:
                self._queue.task_done()

    # -- bolna ---------------------------------------------------------------
    def speak(self, text: str) -> bool:
        """Jumla queue mein daalo. True = queue ho gaya, False = band/skip."""
        text = (text or "").strip()
        if not text or not self.enabled or self._closed:
            return False
        self.start()  # thread mar gaya ho to dobara zinda karo
        self._queue.put(text)
        return True

    def say_phrase(self, key: str, **fmt) -> bool:
        return self.speak(phrase(key, **fmt))

    def reply(self, kind: str, target: str = "") -> bool:
        """Action kind ke hisaab se jawab bolo (ho gaya / khol diya ...)."""
        return self.speak(reply_for(kind, target))

    # -- intezaar / band ------------------------------------------------------
    @property
    def pending(self) -> int:
        return self._queue.qsize()

    def flush(self, timeout: Optional[float] = None) -> bool:
        """Queue khaali honay ka intezaar karo. True = sab bol diya."""
        done = threading.Event()

        def wait() -> None:
            self._queue.join()
            done.set()

        threading.Thread(target=wait, daemon=True).start()
        return done.wait(timeout)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._queue.put(None)
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None


# ---------------------------------------------------------------------------
# Asaan global istemal:  from jay_tez.tts import speak; speak("ho gaya")
# ---------------------------------------------------------------------------
_default: Optional[Speaker] = None
_default_lock = threading.Lock()


def default_speaker() -> Speaker:
    global _default
    with _default_lock:
        if _default is None:
            _default = Speaker()
        return _default


def speak(text: str) -> bool:
    return default_speaker().speak(text)


def say_phrase(key: str, **fmt) -> bool:
    return default_speaker().say_phrase(key, **fmt)
