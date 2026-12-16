"""Safety: khatarnak command pehchano, confirmation ka faisla karo.

Teen darjay:
  safe      -> foran chalao (chrome kholo, scroll, search...)
  caution   -> chal sakta hai, lekin config mein confirm_dangerous on ho
               to pehle poochho (message bhejna, window band karna)
  dangerous -> hamesha poochho, config jo bhi ho (delete, format,
               shutdown, payment)

Emergency stop alag hai: "stop / ruko / band karo" aate hi sab ruk jaye,
koi confirmation nahi.

Sirf stdlib, koi Windows code nahi — Linux par test hota hai.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Union

from .parser import Action

SAFE = "safe"
CAUTION = "caution"
DANGEROUS = "dangerous"

_EMERGENCY = {
    "stop", "ruko", "ruk jao", "rukjao", "band karo", "bas", "bas karo",
    "cancel", "emergency stop", "foran ruko", "sab band karo",
}

# (pattern, wajah) — dangerous: wapas nahi aata / paisa / poora PC.
_DANGEROUS = [
    (r"\b(delete|mita do|mitao|erase|wipe)\b.*\b(file|folder|photo|video|document|sab|all)\b|"
     r"\b(file|folder|photo|video|document)\b.*\b(delete|mita do|mitao|erase|wipe)\b",
     "file/folder delete karna wapas nahi aata"),
    (r"\bformat\b", "format karna poora data mita deta hai"),
    (r"\b(shutdown|shut down|pc band|computer band|power off)\b",
     "PC band ho jayega, khula kaam kho sakta hai"),
    (r"\b(restart|reboot|pc dobara chalao)\b",
     "restart se khula kaam kho sakta hai"),
    (r"\b(payment|pay karo|paisay bhejo|paise bhejo|transfer|send money|"
     r"jazzcash|easypaisa)\b.*\b(bhejo|send|pay|transfer|karo)\b",
     "paison ka mamla hai"),
    (r"\b(factory reset|reset pc|windows dobara)\b",
     "factory reset sab kuch mita deta hai"),
    (r"\b(password|otp|pin code)\b.*\b(bhejo|send|batao|share)\b",
     "password/OTP kabhi share nahi karna"),
]

# caution: asar doosray insaan tak jata hai ya kaam band hota hai.
_CAUTION = [
    (r"\b(message|msg|whatsapp|email|mail)\b.*\b(bhejo|send|bhej do)\b",
     "message doosray insaan ko jayega"),
    (r"\b(bhejo|send karo|bhej do)\b", "kuch bheja ja raha hai"),
    (r"\b(close window|window band|app band|close karo|band kar do)\b",
     "khuli window/app band hogi, unsaved kaam kho sakta hai"),
    (r"\bdelete\b", "delete ki baat hai"),
    (r"\b(lock pc|lock computer|lock screen|pc lock)\b", "PC lock ho jayega"),
    (r"\b(uninstall|install karo)\b", "program install/uninstall hoga"),
]

_DANGEROUS_RES = [(re.compile(p, re.I), w) for p, w in _DANGEROUS]
_CAUTION_RES = [(re.compile(p, re.I), w) for p, w in _CAUTION]


@dataclass
class SafetyResult:
    level: str                       # safe | caution | dangerous
    reasons: List[str] = field(default_factory=list)
    emergency_stop: bool = False

    @property
    def is_safe(self) -> bool:
        return self.level == SAFE and not self.emergency_stop

    def confirmation_question(self, text: str) -> str:
        """User se poochne wala sawal (Roman Urdu)."""
        wajah = "; ".join(self.reasons) if self.reasons else "ye aham hai"
        return f"Pakka? '{text}' — {wajah}. Haan bolo to kar dun."


def _normalize(text: str) -> str:
    t = text.strip().lower()
    t = re.sub(r"[.!?،۔]+$", "", t)
    return re.sub(r"\s+", " ", t)


def is_emergency_stop(text: str) -> bool:
    """'stop / ruko / band karo' — foran sab roko, sawal nahi."""
    return _normalize(text) in _EMERGENCY


def classify(command: Union[str, Action]) -> SafetyResult:
    """Command (text ya parsed Action) ka khatra naapo."""
    if isinstance(command, Action):
        text = command.raw or command.target
        # Action ki qisam se seedha ishara: stop = emergency.
        if command.kind == "stop":
            return SafetyResult(SAFE, ["rukne ka hukum"], emergency_stop=True)
    else:
        text = command

    if is_emergency_stop(text):
        return SafetyResult(SAFE, ["rukne ka hukum"], emergency_stop=True)

    t = _normalize(text)
    reasons = [w for pat, w in _DANGEROUS_RES if pat.search(t)]
    if reasons:
        return SafetyResult(DANGEROUS, reasons)
    reasons = [w for pat, w in _CAUTION_RES if pat.search(t)]
    if reasons:
        return SafetyResult(CAUTION, reasons)
    return SafetyResult(SAFE)


def needs_confirmation(
    command: Union[str, Action], confirm_dangerous: bool = True
) -> bool:
    """Kya chalane se pehle user se poochhna zaroori hai?

    dangerous -> hamesha haan. caution -> sirf jab config mein
    confirm_dangerous on ho. safe / emergency stop -> kabhi nahi
    (rukna kabhi confirm nahi hota).
    """
    result = classify(command)
    if result.emergency_stop or result.level == SAFE:
        return False
    if result.level == DANGEROUS:
        return True
    return bool(confirm_dangerous)
