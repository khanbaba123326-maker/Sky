"""Config: JAY ki settings ek JSON file mein (default ~/.jay-tez/config.json).

Defaults code mein hain; user ki file sirf woh cheezein badalti hai jo
us ne set ki hon. Ghalat values (maslan language="xx") chup chaap
default par wapas aa jati hain — config ki galti se system nahi rukta.

Sirf stdlib.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

DEFAULT_PATH = os.path.join(os.path.expanduser("~"), ".jay-tez", "config.json")

DEFAULTS: Dict[str, Any] = {
    "language": "ur",            # "ur" (Roman Urdu) ya "en"
    "wake_word": "jay",          # jis lafz par JAY sunna shuru kare
    "tts": True,                 # bol kar jawab de ya nahi
    "tts_rate": 175,             # bolne ki raftaar (words per minute)
    "confirm_dangerous": True,   # khatarnak command se pehle poochho
    "speed_mode": "tez",         # "tez" | "balanced" | "safe"
    "history_enabled": True,     # command history save ho ya nahi
    "preview_plans": True,       # multi-step plan chalane se pehle dikhao
}

_CHOICES = {
    "language": {"ur", "en"},
    "speed_mode": {"tez", "balanced", "safe"},
}
_BOOL_KEYS = {"tts", "confirm_dangerous", "history_enabled", "preview_plans"}

# config.example.json mein har setting ki samjh (JSON mein comments nahi hote,
# is liye "_help" wala hissa rakha hai — load karte waqt ye ignore hota hai).
_HELP = {
    "language": "ur = Roman Urdu, en = English",
    "wake_word": "woh lafz jis par JAY sunna shuru kare, maslan 'jay'",
    "tts": "true = bol kar jawab, false = sirf screen par text",
    "tts_rate": "bolne ki raftaar, 100 (ahista) se 300 (tez)",
    "confirm_dangerous": "true = delete/shutdown/payment se pehle poochho",
    "speed_mode": "tez = sab se tez, balanced = darmiyana, safe = har step confirm",
    "history_enabled": "true = commands yaad rakho ('phir se karo' ke liye)",
    "preview_plans": "true = multi-step plan pehle dikhao, phir chalao",
}


def _clean_value(key: str, value: Any) -> Any:
    """Ek value ko check karo; ghalat ho to default wapas."""
    default = DEFAULTS[key]
    if key in _CHOICES:
        v = str(value).strip().lower()
        return v if v in _CHOICES[key] else default
    if key in _BOOL_KEYS:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            if value.strip().lower() in ("true", "yes", "haan", "1"):
                return True
            if value.strip().lower() in ("false", "no", "nahi", "0"):
                return False
        return default
    if key == "tts_rate":
        try:
            return max(100, min(300, int(value)))
        except (TypeError, ValueError):
            return default
    if key == "wake_word":
        v = str(value).strip().lower()
        return v or default
    return value


def validate(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Kachi dict ko saaf config banao: sirf maloom keys, sahi values."""
    cfg = dict(DEFAULTS)
    if isinstance(raw, dict):
        for key in DEFAULTS:
            if key in raw:
                cfg[key] = _clean_value(key, raw[key])
    return cfg


def load_config(path: Optional[str] = None) -> Dict[str, Any]:
    """File se config parho; file na ho/kharab ho to defaults."""
    p = path or DEFAULT_PATH
    try:
        with open(p, "r", encoding="utf-8") as f:
            return validate(json.load(f))
    except (OSError, ValueError):
        return dict(DEFAULTS)


def save_config(cfg: Dict[str, Any], path: Optional[str] = None) -> str:
    """Config file mein likho (validate kar ke). Path wapas deta hai."""
    p = path or DEFAULT_PATH
    folder = os.path.dirname(os.path.abspath(p))
    os.makedirs(folder, exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(validate(cfg), f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)
    return p


def set_value(cfg: Dict[str, Any], key: str, value: Any) -> Dict[str, Any]:
    """Ek setting badlo (nayi dict wapas; asal cfg nahi badalti).

    ValueError agar key maloom na ho.
    """
    if key not in DEFAULTS:
        raise ValueError(
            f"maloom setting nahi: {key!r} (ye hain: {', '.join(sorted(DEFAULTS))})"
        )
    out = validate(cfg)
    out[key] = _clean_value(key, value)
    return out


def write_example(path: Optional[str] = None) -> str:
    """config.example.json banao: defaults + har setting ki samjh."""
    p = path or os.path.join(
        os.path.dirname(os.path.abspath(DEFAULT_PATH)), "config.example.json"
    )
    folder = os.path.dirname(os.path.abspath(p))
    os.makedirs(folder, exist_ok=True)
    data = dict(DEFAULTS)
    data["_help"] = dict(_HELP)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return p
