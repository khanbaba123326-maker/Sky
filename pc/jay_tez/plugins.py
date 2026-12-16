"""Plugin system — JAY PC TEZ ko apni commands sikhao, code chhede baghair.

Tareeqa: project ke plugins/ folder mein ek .py file daalo jisme
register(registry) function ho:

    def salaam(text, match):
        return "Wa alaikum assalam!"

    def register(registry):
        registry.register(r"^salaam\\b.*", salaam, name="salaam")

Handler ko (text, match) milta hai — match regex ka match object hai,
groups se hisse nikal sakte ho. Handler string wapas kare to wohi jawab
bola/dikhaya jata hai; None wapas kare to command aage parser ko jati hai.

Doosra asaan tareeqa: file mein COMMANDS list rakho:
    COMMANDS = [(r"^salaam\\b.*", salaam)]

SAFETY: plugin ek Python file hai, woh tumhare PC par tumhare hi haq se
chalti hai. Sirf wohi plugin daalo jis par bharosa ho — kisi ajnabi ki
bheji hui file plugins/ mein mat rakho.

Sirf stdlib. Kharab plugin load fail ho to baaki system chalta rehta hai;
ghalti LoadReport.errors mein mil jati hai.
"""
from __future__ import annotations

import importlib.util
import os
import re
import sys
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Pattern, Union

Handler = Callable[[str, "re.Match"], Optional[str]]


@dataclass
class PluginCommand:
    pattern: Pattern
    handler: Handler
    name: str = ""
    description: str = ""
    source: str = ""          # kis file se aayi ("" = code se register hui)


@dataclass
class PluginMatch:
    command: PluginCommand
    match: "re.Match"
    text: str

    @property
    def groups(self) -> tuple:
        return self.match.groups()


@dataclass
class LoadReport:
    loaded: List[str] = field(default_factory=list)    # file names
    errors: Dict[str, str] = field(default_factory=dict)  # file -> ghalti

    @property
    def ok(self) -> bool:
        return not self.errors


class PluginRegistry:
    """Commands ki list; boli hui baat ko pehle yahan match karo,
    match na ho to asal parser chale."""

    def __init__(self):
        self._commands: List[PluginCommand] = []

    def register(self, pattern: Union[str, Pattern], handler: Handler,
                 name: str = "", description: str = "",
                 source: str = "") -> PluginCommand:
        compiled = re.compile(pattern, re.I) if isinstance(pattern, str) else pattern
        cmd = PluginCommand(compiled, handler,
                            name or getattr(handler, "__name__", "plugin"),
                            description, source)
        self._commands.append(cmd)
        return cmd

    def command(self, pattern: Union[str, Pattern], **kw):
        """Decorator wala tareeqa: @registry.command(r"^salaam.*")"""
        def wrap(fn: Handler) -> Handler:
            self.register(pattern, fn, **kw)
            return fn
        return wrap

    @property
    def commands(self) -> List[PluginCommand]:
        return list(self._commands)

    def match(self, text: str) -> Optional[PluginMatch]:
        t = re.sub(r"\s+", " ", text.strip().lower())
        for cmd in self._commands:
            m = cmd.pattern.search(t)
            if m:
                return PluginMatch(cmd, m, text)
        return None

    def dispatch(self, text: str) -> Optional[str]:
        """Match ho to handler chalao aur jawab wapas karo, warna None.
        Handler ki ghalti par bhi None (system rukta nahi) lekin ghalti
        last_error mein reh jati hai."""
        found = self.match(text)
        if found is None:
            return None
        try:
            result = found.command.handler(text, found.match)
        except Exception as exc:  # plugin mare to Jay na mare
            self.last_error = exc
            return None
        return result

    last_error: Optional[Exception] = None


# ---------------------------------------------------------------------------
# Folder se load karna
# ---------------------------------------------------------------------------

def default_plugins_dir() -> str:
    """Project root ka plugins/ folder (jay_tez ke ek upar)."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "plugins")


def _load_one(path: str, registry: PluginRegistry) -> None:
    mod_name = "jay_plugin_" + os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location(mod_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"plugin load nahi hua: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)

    before = len(registry.commands)
    register = getattr(module, "register", None)
    if callable(register):
        register(registry)
    for entry in getattr(module, "COMMANDS", []) or []:
        pattern, handler = entry[0], entry[1]
        registry.register(pattern, handler, source=os.path.basename(path))
    # source ka naam un commands par bhi lagao jo register() se aayi hain
    for cmd in registry._commands[before:]:
        if not cmd.source:
            cmd.source = os.path.basename(path)
    if len(registry.commands) == before:
        raise ValueError("plugin ne koi command register nahi ki "
                         "(register(registry) ya COMMANDS chahiye)")


def load_plugins(folder: Optional[str] = None,
                 registry: Optional[PluginRegistry] = None) -> LoadReport:
    """folder ki har .py file load karo ( _ se shuru wali chhod kar).
    Ek file kharab ho to baaki phir bhi load hoti hain."""
    folder = folder or default_plugins_dir()
    registry = registry if registry is not None else default_registry()
    report = LoadReport()
    if not os.path.isdir(folder):
        return report
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".py") or name.startswith("_"):
            continue
        path = os.path.join(folder, name)
        try:
            _load_one(path, registry)
            report.loaded.append(name)
        except Exception as exc:
            report.errors[name] = f"{type(exc).__name__}: {exc}"
    return report


# ---------------------------------------------------------------------------
# Global registry — asaan istemal
# ---------------------------------------------------------------------------
_default: Optional[PluginRegistry] = None


def default_registry() -> PluginRegistry:
    global _default
    if _default is None:
        _default = PluginRegistry()
    return _default


def register(pattern, handler, **kw) -> PluginCommand:
    return default_registry().register(pattern, handler, **kw)


def dispatch(text: str) -> Optional[str]:
    return default_registry().dispatch(text)
