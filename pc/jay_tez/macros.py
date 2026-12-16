"""Named macros: kai commands ek naam ke neeche save kar ke ek bol par chalao.

Macro = command strings ki list, maslan:
    "subah-ka-kaam" -> ["chrome kholo", "gmail kholo", "whatsapp kholo"]

User ke macros JSON file mein rehte hain (default ~/.jay-tez/macros.json).
Built-in macros code mein hain; user unhi naamon se apna version save kar
le to user wala jeet-ta hai, aur delete karne par built-in wapas aa jata hai.

Sirf stdlib. Chalana caller ke runner callable se hota hai, is liye ye
module executor ko import nahi karta aur Linux par test ho jata hai.
"""
from __future__ import annotations

import json
import os
import re
from typing import Callable, Dict, List, Optional

DEFAULT_PATH = os.path.join(os.path.expanduser("~"), ".jay-tez", "macros.json")

# Built-in macros — Naimat ke roz ke kaam.
BUILTIN_MACROS: Dict[str, List[str]] = {
    # Subah PC khulte hi: browser, mail, WhatsApp.
    "subah-ka-kaam": [
        "chrome kholo",
        "gmail kholo",
        "whatsapp kholo",
    ],
    # Video post karne se pehle ki tayyari: YouTube + Facebook + WhatsApp.
    "video-posting-tayyari": [
        "chrome kholo",
        "youtube kholo",
        "facebook kholo",
        "whatsapp kholo",
    ],
    # Dukaan ki website aur WhatsApp orders check karna.
    "dukaan-check": [
        "open akkhanenterprises.store",
        "whatsapp kholo",
    ],
}


def normalize_name(name: str) -> str:
    """'Subah Ka Kaam' / 'subah_ka_kaam' -> 'subah-ka-kaam'."""
    n = name.strip().lower()
    n = re.sub(r"[\s_]+", "-", n)
    n = re.sub(r"[^a-z0-9\-]", "", n)
    return re.sub(r"-+", "-", n).strip("-")


class MacroStore:
    """Macros ki dukaan: built-in + user ke save kiye hue (JSON file)."""

    def __init__(self, path: Optional[str] = None):
        self.path = path or DEFAULT_PATH
        self._user: Dict[str, List[str]] = {}
        self.load()

    # --- file load/save -------------------------------------------------
    def load(self) -> None:
        """File se user macros parho. File na ho ya kharab ho to khaali."""
        self._user = {}
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        if isinstance(data, dict):
            for name, cmds in data.items():
                if isinstance(cmds, list):
                    clean = [str(c).strip() for c in cmds if str(c).strip()]
                    if clean:
                        self._user[normalize_name(str(name))] = clean

    def _save_file(self) -> None:
        folder = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(folder, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._user, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.path)  # aadhi likhi file kabhi asal na bane

    # --- dekhna ---------------------------------------------------------
    def list_names(self) -> List[str]:
        """Saaray macro naam (built-in + user), sorted."""
        return sorted(set(BUILTIN_MACROS) | set(self._user))

    def exists(self, name: str) -> bool:
        return normalize_name(name) in self.list_names()

    def is_builtin(self, name: str) -> bool:
        return normalize_name(name) in BUILTIN_MACROS

    def get(self, name: str) -> Optional[List[str]]:
        """Macro ki commands ki copy; na mile to None. User wala pehle."""
        key = normalize_name(name)
        if key in self._user:
            return list(self._user[key])
        if key in BUILTIN_MACROS:
            return list(BUILTIN_MACROS[key])
        return None

    def describe(self, name: str) -> str:
        cmds = self.get(name)
        if cmds is None:
            return f"Macro '{name}' nahi mila."
        lines = [f"Macro '{normalize_name(name)}' ({len(cmds)} commands):"]
        lines.extend(f"  {i + 1}. {c}" for i, c in enumerate(cmds))
        return "\n".join(lines)

    # --- badalna --------------------------------------------------------
    def save(
        self, name: str, commands: List[str], overwrite: bool = False
    ) -> str:
        """Naya macro save karo. Naam wapas deta hai (normalized).

        ValueError agar naam khaali ho, commands khaali hon, ya naam
        pehle se ho aur overwrite=False ho.
        """
        key = normalize_name(name)
        if not key:
            raise ValueError("macro ka naam khaali nahi ho sakta")
        clean = [str(c).strip() for c in commands if str(c).strip()]
        if not clean:
            raise ValueError("macro mein kam se kam ek command hona chahiye")
        if key in self._user and not overwrite:
            raise ValueError(
                f"macro '{key}' pehle se hai — overwrite=True do ya naya naam rakho"
            )
        self._user[key] = clean
        self._save_file()
        return key

    def delete(self, name: str) -> bool:
        """User macro hatao. Built-in delete nahi hota (user override hat-te
        hi built-in wapas aa jata hai). True agar kuch hata."""
        key = normalize_name(name)
        if key not in self._user:
            return False
        del self._user[key]
        self._save_file()
        return True

    # --- chalana --------------------------------------------------------
    def run(
        self, name: str, runner: Callable[[str], str]
    ) -> List[str]:
        """Har command bari bari runner ko do; results ki list wapas.

        Runner aam tor par main loop ka hota hai jo command ko parse +
        execute karta hai. Macro na mile to ValueError.
        """
        cmds = self.get(name)
        if cmds is None:
            raise ValueError(f"macro '{name}' nahi mila")
        return [runner(cmd) for cmd in cmds]
