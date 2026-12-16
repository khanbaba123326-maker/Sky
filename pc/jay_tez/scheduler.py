"""Reminders aur timers — JAY PC TEZ.

Bolo: "10 minute baad yaad dilao ke paani peena hai"
      "roz subah 9 baje yaad dilao dawaai"
      "remind me in 2 hours to call"

Schedule JSON file mein save hota hai taake PC band honay ke baad bhi
reminder yaad rahe. Background thread har second due check karta hai;
due reminder par callback chalta hai (masalan TTS se bolna).

Sirf stdlib. Thread runner guard ke saath hai — do dafa start karne se
do thread nahi bante, callback ki ghalti thread ko nahi maarti.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Callable, List, Optional

# Roman Urdu number words jo bolne mein aate hain.
NUMBER_WORDS = {
    "ek": 1, "aik": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "chhe": 6, "che": 6, "saat": 7, "aath": 8,
    "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "pandrah": 15,
    "bees": 20, "tees": 30, "chaalees": 40, "pachaas": 50, "saath": 60,
}
UNIT_SECONDS = {
    "second": 1, "seconds": 1, "sec": 1,
    "minute": 60, "minutes": 60, "min": 60, "mint": 60,
    "ghanta": 3600, "ghante": 3600, "ghanton": 3600,
    "hour": 3600, "hours": 3600,
    "din": 86400, "day": 86400, "days": 86400,
}


@dataclass
class Reminder:
    text: str
    due_at: float                      # epoch seconds
    repeat: str = "once"               # "once" | "daily" | "weekly"
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    command: str = ""                  # due par chalane wala command (optional)
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Reminder":
        return cls(
            text=str(data.get("text", "")),
            due_at=float(data.get("due_at", 0)),
            repeat=str(data.get("repeat", "once")),
            id=str(data.get("id") or uuid.uuid4().hex[:8]),
            command=str(data.get("command", "")),
            created_at=float(data.get("created_at", time.time())),
        )

    def due_human(self) -> str:
        return datetime.fromtimestamp(self.due_at).strftime("%d %b %H:%M")


# ---------------------------------------------------------------------------
# Boli hui command se reminder banana
# ---------------------------------------------------------------------------

_NUM = r"(\d+|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")"
_UNIT = r"(seconds?|sec|minutes?|min|mint|ghanta|ghante|ghanton|hours?|din|days?)"
_TIME = r"(\d{1,2})(?::(\d{2}))?\s*(baje|am|pm)?"


def _number(token: str) -> int:
    return int(token) if token.isdigit() else NUMBER_WORDS[token]


def _clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text.strip(" .,!?"))
    text = re.sub(r"^(ke|ki|to|that)\s+", "", text, flags=re.I)
    return text.strip() or "yaad karo"


def _at_time(now: datetime, hour: int, minute: int, hint: str) -> datetime:
    """'raat 9 baje' = 21:00, 'subah 9 baje' = 09:00. Waqt guzar gaya ho
    to kal ka wahi waqt."""
    if hint in ("raat", "shaam", "sham", "pm") and hour < 12:
        hour += 12
    if hint == "am" and hour == 12:
        hour = 0
    due = now.replace(hour=hour % 24, minute=minute, second=0, microsecond=0)
    if due <= now:
        due += timedelta(days=1)
    return due


def parse_reminder(text: str, now: Optional[float] = None) -> Optional[Reminder]:
    """Boli hui command -> Reminder, ya None agar reminder wali baat na ho.

    Samajhta hai:
      "10 minute baad yaad dilao ke paani peena hai"
      "das minute baad meeting yaad dilana"
      "aadha ghanta baad yaad dilao"           (30 minute)
      "roz subah 9 baje yaad dilao dawaai"     (daily)
      "raat 10:30 baje yaad dilao"             (aaj/kal 22:30)
      "remind me in 2 hours to call ali"
      "remind me at 9:30 to take medicine"
    """
    raw = text.strip()
    t = re.sub(r"\s+", " ", raw.lower().strip(" .!?"))
    now_dt = datetime.fromtimestamp(now if now is not None else time.time())

    if not any(w in t for w in ("yaad dila", "remind", "timer", "alarm")):
        return None

    daily = bool(re.search(r"\b(roz|har roz|daily|every day)\b", t))

    # "aadha ghanta baad ..."
    m = re.search(r"aadha\s+ghanta\s+baad\s*(.*)", t)
    if m:
        rest = re.sub(r"yaad\s+dila\w*", "", m.group(1)).strip()
        return Reminder(_clean_text(rest),
                        (now_dt + timedelta(minutes=30)).timestamp(),
                        "daily" if daily else "once")

    # "X N minute baad yaad dilana" — cheez pehle, waqt baad mein (pehle check)
    m = re.search(rf"^(.+?)\s+{_NUM}\s*{_UNIT}\s+baad\s+yaad\s+dila\w*$", t)
    if m and m.group(1).strip() not in NUMBER_WORDS:
        seconds = _number(m.group(2)) * UNIT_SECONDS[m.group(3)]
        return Reminder(_clean_text(m.group(1)),
                        (now_dt + timedelta(seconds=seconds)).timestamp(),
                        "daily" if daily else "once")

    # "N minute/ghante baad [X] yaad dilao [ke Y]"  /  "remind me in N ..."
    m = re.search(rf"{_NUM}\s*{_UNIT}\s+baad\s*(.*)", t) or \
        re.search(rf"remind me in\s+{_NUM}\s*{_UNIT}\s*(?:to\s+)?(.*)", t)
    if m:
        seconds = _number(m.group(1)) * UNIT_SECONDS[m.group(2)]
        rest = re.sub(r"yaad\s+dila\w*", "", m.group(3)).strip()
        return Reminder(_clean_text(rest),
                        (now_dt + timedelta(seconds=seconds)).timestamp(),
                        "daily" if daily else "once")

    # Waqt wala: "roz subah 9 baje yaad dilao dawaai" / "remind me at 9:30 ..."
    m = re.search(rf"(subah|raat|shaam|sham|dopahar)?\s*{_TIME}\s*(.*)", t)
    if m and (m.group(4) or daily or "remind me at" in t):
        hint = m.group(1) or (m.group(4) or "")
        rest = re.sub(r"yaad\s+dila\w*", "", m.group(5) or "").strip()
        rest = re.sub(r"^(roz|har roz|daily|par|pe|ko)\s+", "", rest)
        due = _at_time(now_dt, int(m.group(2)), int(m.group(3) or 0), hint)
        return Reminder(_clean_text(rest), due.timestamp(),
                        "daily" if daily else "once")

    return None


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------

def default_schedule_path() -> str:
    """Project folder mein schedule.json (jay_tez ke ek upar)."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "schedule.json")


class Scheduler:
    """Reminders ki list + JSON save/load + background due-check thread."""

    def __init__(self, path: Optional[str] = None):
        self.path = path
        self._items: List[Reminder] = []
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self.last_error: Optional[Exception] = None
        if path and os.path.isfile(path):
            self.load()

    # -- jodna / hatana -------------------------------------------------------
    def add(self, reminder: Reminder) -> Reminder:
        with self._lock:
            self._items.append(reminder)
            self._items.sort(key=lambda r: r.due_at)
        self.save()
        return reminder

    def add_in(self, seconds: float, text: str, command: str = "") -> Reminder:
        return self.add(Reminder(text, time.time() + seconds, command=command))

    def add_daily(self, hour: int, minute: int, text: str,
                  command: str = "") -> Reminder:
        due = _at_time(datetime.now(), hour, minute, "")
        return self.add(Reminder(text, due.timestamp(), "daily", command=command))

    def add_from_text(self, text: str) -> Optional[Reminder]:
        """Boli hui command se reminder banao aur jod do (na bane to None)."""
        reminder = parse_reminder(text)
        return self.add(reminder) if reminder else None

    def cancel(self, reminder_id: str) -> bool:
        with self._lock:
            before = len(self._items)
            self._items = [r for r in self._items if r.id != reminder_id]
            removed = len(self._items) != before
        if removed:
            self.save()
        return removed

    def pending(self) -> List[Reminder]:
        with self._lock:
            return list(self._items)

    # -- due check -------------------------------------------------------------
    def due(self, now: Optional[float] = None) -> List[Reminder]:
        """Jo reminders ka waqt aa gaya, woh wapas karo.

        once wale list se nikal jate hain; daily/weekly agle din/hafte par
        chale jate hain. Ye function thread ke baghair bhi test ho sakta hai.
        """
        now = time.time() if now is None else now
        fired: List[Reminder] = []
        with self._lock:
            keep: List[Reminder] = []
            for r in self._items:
                if r.due_at <= now:
                    fired.append(r)
                    if r.repeat in ("daily", "weekly"):
                        step = 86400 if r.repeat == "daily" else 604800
                        while r.due_at <= now:
                            r.due_at += step
                        keep.append(r)
                else:
                    keep.append(r)
            self._items = sorted(keep, key=lambda r: r.due_at)
        if fired:
            self.save()
        return fired

    # -- JSON save / load --------------------------------------------------------
    def save(self) -> None:
        if not self.path:
            return
        data = [r.to_dict() for r in self.pending()]
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)  # aadhi file kabhi nahi bachegi

    def load(self) -> int:
        if not self.path or not os.path.isfile(self.path):
            return 0
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            items = [Reminder.from_dict(d) for d in data if isinstance(d, dict)]
        except (OSError, ValueError) as exc:
            self.last_error = exc
            return 0
        with self._lock:
            self._items = sorted(items, key=lambda r: r.due_at)
        return len(items)

    # -- background thread -------------------------------------------------------
    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, on_due: Callable[[Reminder], None],
              interval: float = 1.0) -> bool:
        """Due-check thread chalao. Pehle se chal raha ho to False (guard)."""
        if self.running:
            return False
        self._stop.clear()

        def runner() -> None:
            while not self._stop.wait(interval):
                try:
                    for reminder in self.due():
                        try:
                            on_due(reminder)
                        except Exception as exc:  # callback mare to thread na mare
                            self.last_error = exc
                except Exception as exc:
                    self.last_error = exc

        self._thread = threading.Thread(
            target=runner, name="jay-scheduler", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
