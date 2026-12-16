"""Multi-step planner: ek jumla -> kai steps ka plan.

Naimat ek hi saans mein bol sakta hai:
    "chrome kholo phir gmail kholo aur phir whatsapp par click karo"
Planner isay steps mein todta hai, har step ko parser.parse se Action
banata hai, aur chalane se pehle preview dikhane ke qabil text deta hai.
Jo step samajh na aaye woh alag se mark hota hai (unknown) taake
executor usay chhod de ya vision fallback ko de de — poora plan fail nahi hota.

Sirf stdlib. Windows-specific kuch nahi, is liye Linux par bhi test hota hai.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from .parser import Action, parse

# Mazboot separators: ye hamesha naya step shuru karte hain.
_STRONG = re.compile(
    r"\s*(?:;|\baur\s+phir\b|\bphir\s+uske\s+baad\b|\buske\s+baad\b|"
    r"\biske\s+baad\b|\bphir\b|\band\s+then\b|\bthen\b|\bafter\s+that\b)\s*",
    re.IGNORECASE,
)

# Kamzor separators ("and" / "aur" / comma): sirf tab todo jab agla hissa
# kisi maloom command-verb se shuru ho. Warna "type salt and pepper" jaisi
# type-payload galti se toot jayegi.
_VERBS = (
    r"open|kholo|khol\s+do|chalao|start|click|dabao|press|type|likho|"
    r"likh\s+do|write|search|dhoondo|scroll|enter|escape|esc|tab|save|"
    r"copy|paste|undo|refresh|screenshot|mute|stop|ruko|band\s+karo|"
    r"volume|close|minimize|maximize|lock"
)
_WEAK = re.compile(
    r"\s*(?:,|\band\b|\baur\b)\s+(?=(?:%s)\b)" % _VERBS, re.IGNORECASE
)
# "chrome kholo aur gmail kholo" — dusra hissa app-name + kholo se shuru hota
# hai, verb se nahi. Us surat ke liye alag pattern.
_WEAK_APP = re.compile(
    r"\s*(?:,|\band\b|\baur\b)\s+(?=[\w .\-]+?\s+(?:kholo|khol\s+do|chalao)\b)",
    re.IGNORECASE,
)


def split_commands(text: str) -> List[str]:
    """Ek jumlay ko alag alag command strings mein todo."""
    if not text or not text.strip():
        return []
    parts: List[str] = []
    for chunk in _STRONG.split(text.strip()):
        if not chunk or not chunk.strip():
            continue
        # Kamzor separator par mazeed todo (dono patterns bari bari).
        sub = [chunk]
        for pat in (_WEAK, _WEAK_APP):
            nxt: List[str] = []
            for piece in sub:
                nxt.extend(p for p in pat.split(piece) if p and p.strip())
            sub = nxt
        parts.extend(p.strip(" ,.") for p in sub if p.strip(" ,."))
    return [p for p in parts if p]


def describe_action(action: Action) -> str:
    """Action ko insaan ke parhne layak Roman Urdu mein badlo (preview ke liye)."""
    kind, target = action.kind, action.target
    if kind == "open_app":
        return f"{action.extra.get('name', target)} kholo"
    if kind == "open_url":
        return f"website kholo: {target}"
    if kind == "click_text":
        return f"'{target}' par click karo"
    if kind == "type":
        return f"likho: {target!r}"
    if kind == "key":
        return f"key dabao: {target}"
    if kind == "scroll":
        simt = "neeche" if target == "down" else "upar"
        return f"scroll {simt}"
    if kind == "search":
        engine = action.extra.get("engine", "google")
        return f"{engine} par search karo: {target}"
    if kind == "system":
        return f"system: {target}"
    if kind == "stop":
        return "ruk jao"
    return f"samajh nahi aaya: {target!r}"


@dataclass
class PlanStep:
    """Plan ka ek step: asal text + uska parsed Action."""

    index: int          # 1-based number (preview mein yahi dikhta hai)
    text: str           # user ke jumlay ka woh hissa
    action: Action

    @property
    def known(self) -> bool:
        return self.action.kind != "unknown"

    def describe(self) -> str:
        nishan = "" if self.known else "  ⚠ (samajh nahi aaya)"
        return f"{self.index}. {describe_action(self.action)}{nishan}"


@dataclass
class Plan:
    """Poora multi-step plan."""

    raw: str
    steps: List[PlanStep] = field(default_factory=list)

    @property
    def is_multi(self) -> bool:
        return len(self.steps) > 1

    @property
    def known_steps(self) -> List[PlanStep]:
        return [s for s in self.steps if s.known]

    @property
    def unknown_steps(self) -> List[PlanStep]:
        return [s for s in self.steps if not s.known]

    @property
    def all_known(self) -> bool:
        return bool(self.steps) and not self.unknown_steps

    def preview(self) -> str:
        """Chalane se pehle dikhane/sunane wala preview text."""
        if not self.steps:
            return "Koi step nahi bana — kuch samajh nahi aaya."
        if not self.is_multi:
            return f"Plan: {describe_action(self.steps[0].action)}"
        lines = [f"Plan ({len(self.steps)} steps):"]
        lines.extend("  " + s.describe() for s in self.steps)
        if self.unknown_steps:
            lines.append(
                f"  ({len(self.unknown_steps)} step samajh nahi aaya — "
                "woh chhod diya jayega)"
            )
        return "\n".join(lines)


def make_plan(
    text: str,
    parser_fn: Optional[Callable[[str], Action]] = None,
) -> Plan:
    """Jumlay se Plan banao. parser_fn inject karne se test asaan hota hai."""
    fn = parser_fn or parse
    steps = [
        PlanStep(index=i + 1, text=part, action=fn(part))
        for i, part in enumerate(split_commands(text))
    ]
    return Plan(raw=text, steps=steps)
