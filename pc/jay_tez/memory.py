"""Command history + seekhna: JAY ko yaad rahe kya kya bola gaya.

Har command ek line JSON (JSONL) mein save hota hai
(default ~/.jay-tez/history.jsonl). Is se milta hai:
  - "phir se karo" -> aakhri command dobara
  - aksar use honay walay commands (suggestions / tez shortcuts ke liye)
  - stats: kitne commands, kitne kamyab, sab se zyada kya bola gaya

Sirf stdlib. Kharab lines chup chaap skip ho jati hain — history file
kabhi poora system nahi girayegi.
"""
from __future__ import annotations

import json
import os
import re
import time
from collections import Counter
from typing import Dict, List, Optional, Tuple

DEFAULT_PATH = os.path.join(os.path.expanduser("~"), ".jay-tez", "history.jsonl")

# "phir se karo" wali baatein — ye khud command nahi, repeat ka ishara hain.
_REPEAT_PHRASES = {
    "phir se karo", "phir se kar do", "phir karo", "dobara karo",
    "dobara kar do", "wahi phir", "wahi phir se", "wahi dobara",
    "repeat", "again", "do it again", "same again",
}


def _normalize(text: str) -> str:
    t = text.strip().lower()
    t = re.sub(r"[.!?،۔]+$", "", t)
    return re.sub(r"\s+", " ", t)


def is_repeat_request(text: str) -> bool:
    """Kya user 'phir se karo' keh raha hai?"""
    return _normalize(text) in _REPEAT_PHRASES


class CommandMemory:
    """History file ka rakhwala."""

    def __init__(self, path: Optional[str] = None):
        self.path = path or DEFAULT_PATH

    # --- likhna ---------------------------------------------------------
    def record(
        self,
        text: str,
        kind: str = "",
        success: bool = True,
        ts: Optional[float] = None,
    ) -> dict:
        """Ek command history mein daalo; entry wapas deta hai."""
        entry = {
            "ts": time.time() if ts is None else ts,
            "text": text.strip(),
            "kind": kind,
            "success": bool(success),
        }
        folder = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(folder, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    # --- parhna ---------------------------------------------------------
    def entries(self, limit: Optional[int] = None) -> List[dict]:
        """Saari entries (purani se nayi). limit ho to aakhri utni."""
        out: List[dict] = []
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        item = json.loads(line)
                    except ValueError:
                        continue  # kharab line skip, baaki history mehfooz
                    if isinstance(item, dict) and item.get("text"):
                        out.append(item)
        except OSError:
            return []
        if limit is not None:
            return out[-limit:] if limit > 0 else []
        return out

    def last_command(self) -> Optional[str]:
        """Aakhri asal command (repeat wali baatein gin-ti mein nahi)."""
        for entry in reversed(self.entries()):
            if not is_repeat_request(entry["text"]):
                return entry["text"]
        return None

    # --- seekhna --------------------------------------------------------
    def frequent(self, n: int = 5) -> List[Tuple[str, int]]:
        """Sab se zyada bolay gaye commands: [(command, kitni baar), ...]."""
        counts = Counter(
            _normalize(e["text"])
            for e in self.entries()
            if not is_repeat_request(e["text"])
        )
        return counts.most_common(n)

    def suggest(self, prefix: str, n: int = 3) -> List[str]:
        """Prefix se shuru honay walay puranay commands (aksar walay pehle)."""
        p = _normalize(prefix)
        if not p:
            return [cmd for cmd, _ in self.frequent(n)]
        return [cmd for cmd, _ in self.frequent(1000) if cmd.startswith(p)][:n]

    def stats(self) -> Dict:
        """History ka khulasa."""
        items = self.entries()
        total = len(items)
        kamyab = sum(1 for e in items if e.get("success", True))
        kinds = Counter(e.get("kind") or "unknown" for e in items)
        top = self.frequent(1)
        return {
            "total": total,
            "unique": len({_normalize(e["text"]) for e in items}),
            "success": kamyab,
            "failed": total - kamyab,
            "success_rate": round(kamyab / total, 3) if total else 0.0,
            "by_kind": dict(kinds),
            "top_command": top[0][0] if top else None,
            "top_count": top[0][1] if top else 0,
            "last_command": self.last_command(),
        }

    def clear(self) -> None:
        """History saaf karo (file hata do)."""
        try:
            os.remove(self.path)
        except OSError:
            pass
