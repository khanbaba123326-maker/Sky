"""Fast-path command parser: Roman Urdu + English -> Action.

Design goal (why this is faster than a screenshot->cloud-vision loop):
known commands are parsed locally in microseconds and executed directly
through Windows UI Automation. No screenshot, no network, no model wait.
Only unknown/complex requests should fall through to a vision model.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field

@dataclass
class Action:
    kind: str                      # open_app, open_url, click_text, type, key, scroll, search, system, stop, unknown
    target: str = ""
    extra: dict = field(default_factory=dict)
    raw: str = ""

APPS = {
    "chrome": "chrome", "browser": "chrome", "google chrome": "chrome",
    "notepad": "notepad", "calculator": "calc", "calc": "calc",
    "file explorer": "explorer", "explorer": "explorer", "files": "explorer",
    "word": "winword", "excel": "excel", "powerpoint": "powerpnt",
    "paint": "mspaint", "cmd": "cmd", "command prompt": "cmd",
    "task manager": "taskmgr", "settings": "ms-settings:",
    "whatsapp": "whatsapp:", "telegram": "telegram:",
    "youtube": "https://youtube.com", "gmail": "https://mail.google.com",
    "facebook": "https://facebook.com", "github": "https://github.com",
    "chatgpt": "https://chatgpt.com", "gemini": "https://gemini.google.com",
}
KEYS = {
    "enter": "enter", "escape": "esc", "esc": "esc", "tab": "tab",
    "backspace": "backspace", "delete": "delete", "space": "space",
    "copy": "ctrl+c", "paste": "ctrl+v", "cut": "ctrl+x", "undo": "ctrl+z",
    "save": "ctrl+s", "select all": "ctrl+a", "refresh": "f5",
    "new tab": "ctrl+t", "close tab": "ctrl+w", "find": "ctrl+f",
}
FILLER = re.compile(r"\b(please|zara|jaldi|foran|abhi|jay|bhai|yaar|karo|kar do|kardo|do|de do)\b")

def _clean(text: str) -> str:
    t = text.strip().lower()
    t = re.sub(r"[.!?،۔]+$", "", t)
    return re.sub(r"\s+", " ", t)

def parse(text: str) -> Action:
    raw = text
    t = _clean(text)

    if t in ("stop", "ruko", "ruk jao", "band karo", "bas", "cancel"):
        return Action("stop", raw=raw)

    # type / likho  (keep original casing of the payload)
    m = re.match(r"(?:type|likho|likh do|write)\s+(.+)", t)
    if m:
        payload = re.sub(r"^(?:type|likho|likh do|write)\s+", "", raw.strip(), flags=re.I)
        return Action("type", payload, raw=raw)

    # search: google/youtube par X search karo | search X
    m = re.match(r"(google|youtube)\s+(?:par|pe|mein)?\s*(.+?)\s*(?:search karo|search|dhoondo)?$", t)
    if m and ("search" in t or "dhoond" in t):
        return Action("search", m.group(2).strip(), {"engine": m.group(1)}, raw)
    m = re.match(r"(?:search|dhoondo|talash karo)\s+(.+)", t)
    if m:
        return Action("search", m.group(1).strip(), {"engine": "google"}, raw)

    # open / kholo
    m = re.match(r"(?:open|kholo|khol do|chalao|start)\s+(.+)", t)
    if m:
        name = FILLER.sub("", m.group(1)).strip()
        if name in APPS:
            v = APPS[name]
            return Action("open_url" if v.startswith("http") else "open_app", v, {"name": name}, raw)
        if re.match(r"[\w-]+(\.[\w-]+)+", name):
            return Action("open_url", "https://" + name, raw=raw)
        return Action("open_app", name, {"name": name}, raw)
    m = re.match(r"(.+?)\s+(?:kholo|khol do|chalao)$", t)
    if m:
        name = m.group(1).strip()
        if name in APPS:
            v = APPS[name]
            return Action("open_url" if v.startswith("http") else "open_app", v, {"name": name}, raw)

    # click X (par click karo)
    m = re.match(r"(?:click|dabao|press)\s+(?:on\s+)?(.+)", t)
    if m:
        target = FILLER.sub("", m.group(1)).strip()
        if target in KEYS:
            return Action("key", KEYS[target], raw=raw)
        return Action("click_text", target, raw=raw)
    m = re.match(r"(.+?)\s+(?:par|pe)\s+click(?:\s+karo)?$", t)
    if m:
        return Action("click_text", m.group(1).strip(), raw=raw)

    # bare key words
    if t in KEYS:
        return Action("key", KEYS[t], raw=raw)

    # scroll
    if "scroll" in t or "neeche" in t or "upar" in t:
        direction = "down" if ("down" in t or "neeche" in t) else "up"
        amount = 600
        m = re.search(r"(\d+)", t)
        if m:
            amount = int(m.group(1)) * 120
        return Action("scroll", direction, {"amount": amount}, raw)

    # system
    if "volume up" in t or "awaz barhao" in t or "awaaz barhao" in t:
        return Action("key", "volumeup", raw=raw)
    if "volume down" in t or "awaz kam" in t or "awaaz kam" in t:
        return Action("key", "volumedown", raw=raw)
    if "mute" in t or "awaz band" in t:
        return Action("key", "volumemute", raw=raw)
    if "screenshot" in t:
        return Action("system", "screenshot", raw=raw)
    if "minimize" in t or "chhota karo" in t:
        return Action("key", "win+down", raw=raw)
    if "maximize" in t or "bara karo" in t:
        return Action("key", "win+up", raw=raw)
    if "close window" in t or "window band" in t or t == "close":
        return Action("key", "alt+f4", raw=raw)
    if "lock" in t and ("pc" in t or "computer" in t or "screen" in t):
        return Action("key", "win+l", raw=raw)

    # --- bara system: naye command groups ---------------------------------
    # repeat / phir se
    if t in ("phir se karo", "phir se", "repeat", "dobara karo", "wahi karo"):
        return Action("repeat", raw=raw)
    # reminder: "10 minute baad yaad dilao chai" / "remind me in 5 minutes call"
    m = re.match(r"(\d+)\s*(minute|min|ghanta|hour|second|sec)\w*\s+baad\s+yaad\s+dilao\s*(.*)", t)
    if m:
        mult = {"minute": 60, "min": 60, "ghanta": 3600, "hour": 3600,
                "second": 1, "sec": 1}[m.group(2)]
        return Action("reminder", m.group(3) or "yaad",
                      {"seconds": int(m.group(1)) * mult}, raw)
    m = re.match(r"remind(?:er)?\s+(?:me\s+)?(?:in\s+)?(\d+)\s*(minute|min|hour|second)\w*\s*(.*)", t)
    if m:
        mult = {"minute": 60, "min": 60, "hour": 3600, "second": 1}[m.group(2)]
        return Action("reminder", m.group(3) or "reminder",
                      {"seconds": int(m.group(1)) * mult}, raw)
    # macro: "macro subah-ka-kaam chalao" / "run macro X"
    m = re.match(r"(?:macro\s+)?([\w-]+)\s+macro\s+(?:chalao|run|karo)?$", t)
    if m:
        return Action("macro", m.group(1), raw=raw)
    m = re.match(r"(?:run|chalao)\s+macro\s+([\w-]+)$", t)
    if m:
        return Action("macro", m.group(1), raw=raw)
    # folders / files
    m = re.match(r"(downloads|documents|desktop|pictures|videos|music)\s+(?:folder\s+)?(?:kholo|open)?$", t)
    if m:
        return Action("open_folder", m.group(1), raw=raw)
    m = re.match(r"(?:file\s+)?(.+?)\s+(?:file\s+)?(?:dhoondo|search karo file|find file)$", t)
    if m and "search" not in t:
        return Action("find_file", m.group(1).strip(), raw=raw)
    m = re.match(r"(?:find|dhoondo)\s+file\s+(.+)", t)
    if m:
        return Action("find_file", m.group(1).strip(), raw=raw)
    if "recycle bin" in t:
        return Action("open_folder", "recycle-bin", raw=raw)
    # window management
    if "alt tab" in t or "doosri window" in t or "window badlo" in t:
        return Action("window", "switch", raw=raw)
    if "left snap" in t or "window left" in t or "aadhi screen left" in t:
        return Action("window", "snap-left", raw=raw)
    if "right snap" in t or "window right" in t or "aadhi screen right" in t:
        return Action("window", "snap-right", raw=raw)
    if "desktop dikhao" in t or "show desktop" in t:
        return Action("window", "show-desktop", raw=raw)
    # media
    if t in ("play", "pause", "chalao gana", "gana band", "play pause"):
        return Action("media", "play-pause", raw=raw)
    if "next gana" in t or "next song" in t or "agla gana" in t:
        return Action("media", "next", raw=raw)
    if "previous gana" in t or "pichla gana" in t or "previous song" in t:
        return Action("media", "previous", raw=raw)
    m = re.match(r"(?:volume|awaz|awaaz)\s+(\d{1,3})(?:\s*(?:percent|%|par|karo))?$", t)
    if m:
        return Action("media", "volume", {"percent": min(100, int(m.group(1)))}, raw)
    # system info / haal
    if any(k in t for k in ("pc ka haal", "system info", "ram kitni", "disk kitni",
                            "battery kitni", "computer ka haal")):
        return Action("info", "system", raw=raw)
    if "time kya" in t or "waqt kya" in t or t in ("time", "waqt"):
        return Action("info", "time", raw=raw)
    # khatarnak (safety confirmation lagegi)
    if "shutdown" in t or "pc band karo" in t or "computer band karo" in t:
        return Action("danger", "shutdown", raw=raw)
    if "restart" in t:
        return Action("danger", "restart", raw=raw)

    return Action("unknown", t, raw=raw)
