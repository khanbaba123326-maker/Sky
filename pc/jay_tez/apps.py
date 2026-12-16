"""Windows app index for Jay Tez: naam -> launch target, fuzzy match, Start Menu scan.

Sirf stdlib. Windows-only kaam sys.platform guard ke peeche hai taake
Linux par tests/import hamesha pass hon. Koi app yahan se launch nahi hota
jab tak launch_app() ko dry_run=False ke saath Windows par na bulaya jaye.
"""
from __future__ import annotations

import difflib
import os
import re
import subprocess
import sys
from pathlib import Path

IS_WINDOWS = sys.platform.startswith("win")

# canonical naam -> launch target
# target teen qisam ke ho sakte hain:
#   "chrome"            -> executable naam (PATH / App Paths se milta hai)
#   "ms-settings:"      -> protocol URI (os.startfile se khulta hai)
#   "https://..."       -> website
#   "shell:..."         -> Windows shell folder
APPS: dict[str, str] = {
    # Browsers
    "chrome": "chrome", "google chrome": "chrome", "browser": "chrome",
    "edge": "msedge", "microsoft edge": "msedge",
    "firefox": "firefox", "brave": "brave", "opera": "opera",
    # Chat / meeting
    "whatsapp": "whatsapp:", "telegram": "telegram:", "discord": "discord",
    "zoom": "zoom", "teams": "ms-teams:", "microsoft teams": "ms-teams:",
    "skype": "skype:", "signal": "signal",
    # Media / creative
    "vlc": "vlc", "obs": "obs64", "obs studio": "obs64",
    "capcut": "capcut", "photoshop": "photoshop", "illustrator": "illustrator",
    "premiere": "premiere pro", "premiere pro": "premiere pro",
    "after effects": "afterfx", "canva": "https://www.canva.com",
    "spotify": "spotify:", "itunes": "itunes", "media player": "wmplayer",
    "movies": "mswindowsvideo:", "photos": "ms-photos:", "camera": "microsoft.windows.camera:",
    "paint": "mspaint", "paint 3d": "ms-paint:", "snipping tool": "snippingtool",
    # Office
    "word": "winword", "microsoft word": "winword",
    "excel": "excel", "microsoft excel": "excel",
    "powerpoint": "powerpnt", "microsoft powerpoint": "powerpnt",
    "outlook": "outlook", "onenote": "onenote", "access": "msaccess",
    "publisher": "mspub", "libreoffice": "soffice",
    # Roz-marra Windows apps
    "notepad": "notepad", "calculator": "calc", "calc": "calc",
    "explorer": "explorer", "file explorer": "explorer", "files": "explorer",
    "settings": "ms-settings:", "control panel": "control",
    "task manager": "taskmgr", "cmd": "cmd", "command prompt": "cmd",
    "powershell": "powershell", "terminal": "wt", "windows terminal": "wt",
    "registry editor": "regedit", "regedit": "regedit",
    "device manager": "devmgmt.msc", "disk management": "diskmgmt.msc",
    "services": "services.msc", "event viewer": "eventvwr",
    "system information": "msinfo32", "msconfig": "msconfig",
    "wordpad": "wordpad", "clock": "ms-clock:", "alarms": "ms-clock:",
    "calendar": "outlookcal:", "mail": "outlookmail:", "maps": "bingmaps:",
    "weather": "bingweather:", "store": "ms-windows-store:",
    "microsoft store": "ms-windows-store:", "xbox": "xbox:",
    "sticky notes": "ms-stickynotes:", "voice recorder": "ms-callrecording:",
    "recycle bin": "shell:RecycleBinFolder",
    # Dev / kaam ke tools
    "vscode": "code", "vs code": "code", "visual studio code": "code",
    "visual studio": "devenv", "git bash": "git-bash", "github desktop": "github",
    "android studio": "studio64", "pycharm": "pycharm64", "intellij": "idea64",
    "postman": "postman", "docker": "docker desktop",
    "notepad++": "notepad++", "sublime": "sublime_text",
    # Remote / file tools
    "anydesk": "anydesk", "teamviewer": "teamviewer", "winrar": "winrar",
    "7zip": "7zfm", "7-zip": "7zfm", "utorrent": "utorrent",
    "idm": "idman", "internet download manager": "idman",
    "everything": "everything", "sharex": "sharex",
    # Websites (browser mein khulti hain)
    "youtube": "https://www.youtube.com", "gmail": "https://mail.google.com",
    "facebook": "https://www.facebook.com", "instagram": "https://www.instagram.com",
    "tiktok": "https://www.tiktok.com", "twitter": "https://x.com", "x": "https://x.com",
    "github": "https://github.com", "chatgpt": "https://chatgpt.com",
    "gemini": "https://gemini.google.com", "google": "https://www.google.com",
    "daraz": "https://www.daraz.pk", "amazon": "https://www.amazon.com",
    "whatsapp web": "https://web.whatsapp.com",
    "google drive": "https://drive.google.com", "drive": "https://drive.google.com",
    "google docs": "https://docs.google.com", "google sheets": "https://sheets.google.com",
    "google maps": "https://maps.google.com", "maps web": "https://maps.google.com",
    "netflix": "https://www.netflix.com", "linkedin": "https://www.linkedin.com",
    "shopify": "https://www.shopify.com", "canva web": "https://www.canva.com",
    "fiverr": "https://www.fiverr.com", "upwork": "https://www.upwork.com",
}

# Galat/bol-chaal wali shaklein -> canonical naam
ALIASES: dict[str, str] = {
    "krome": "chrome", "crome": "chrome", "chrom": "chrome",
    "watsapp": "whatsapp", "whatsap": "whatsapp", "whats app": "whatsapp",
    "tele gram": "telegram", "telgram": "telegram",
    "note pad": "notepad", "calculater": "calculator", "kalkulator": "calculator",
    "file manager": "explorer", "my computer": "explorer", "this pc": "explorer",
    "setting": "settings", "taskmanager": "task manager",
    "controlpanel": "control panel", "vs-code": "vscode", "code": "vscode",
    "photo shop": "photoshop", "power point": "powerpoint",
    "ms word": "word", "ms excel": "excel", "ms paint": "paint",
    "yt": "youtube", "fb": "facebook", "insta": "instagram",
    "recyclebin": "recycle bin", "dustbin": "recycle bin", "kachra": "recycle bin",
    "downloads": "explorer",  # folder ke liye files_ops behtar hai, ye fallback hai
}

_FILLER = re.compile(r"\b(please|zara|jaldi|foran|abhi|jay|karo|kar do|kardo|kholo|khol do|chalao|open|start|launch)\b")


def normalize(name: str) -> str:
    """Naam saaf karo: chhoti abc, extra spaces/filler hatao."""
    t = (name or "").strip().lower()
    t = re.sub(r"[.!?،۔]+$", "", t)
    t = _FILLER.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip()


def target_kind(target: str) -> str:
    if target.startswith(("http://", "https://")):
        return "url"
    if target.startswith("shell:") or target.endswith(":"):
        return "protocol"
    return "exe"


def lookup(name: str) -> dict | None:
    """Exact/alias lookup. Mila to dict, warna None."""
    key = normalize(name)
    key = ALIASES.get(key, key)
    if key in APPS:
        target = APPS[key]
        return {"name": key, "target": target, "kind": target_kind(target), "score": 1.0}
    return None


def fuzzy_match(name: str, limit: int = 5, cutoff: float = 0.55) -> list[dict]:
    """Galat spelling par qareebi apps, best pehle. Exact ho to wahi pehle."""
    key = normalize(name)
    if not key:
        return []
    exact = lookup(key)
    results: list[dict] = [exact] if exact else []
    seen = {exact["name"]} if exact else set()
    candidates = list(APPS) + list(ALIASES)
    for cand in difflib.get_close_matches(key, candidates, n=limit * 3, cutoff=cutoff):
        canon = ALIASES.get(cand, cand)
        if canon in seen or canon not in APPS:
            continue
        seen.add(canon)
        target = APPS[canon]
        results.append({
            "name": canon, "target": target, "kind": target_kind(target),
            "score": round(difflib.SequenceMatcher(None, key, cand).ratio(), 3),
        })
        if len(results) >= limit:
            break
    # Prefix/substring bhi pakro (masalan "photo" -> photoshop)
    if len(results) < limit:
        for cand in APPS:
            if cand in seen:
                continue
            if cand.startswith(key) or key in cand:
                seen.add(cand)
                target = APPS[cand]
                results.append({"name": cand, "target": target,
                                "kind": target_kind(target), "score": 0.5})
                if len(results) >= limit:
                    break
    return results[:limit]


def resolve(name: str) -> dict | None:
    """Pehle exact, warna best fuzzy (score >= 0.6). Kuch na mile to None."""
    exact = lookup(name)
    if exact:
        return exact
    matches = fuzzy_match(name, limit=1)
    if matches and matches[0]["score"] >= 0.6:
        return matches[0]
    return None


def launch_app(name: str, dry_run: bool = True) -> dict:
    """App chalao. Default dry_run=True: sirf plan, kuch launch nahi hota."""
    found = resolve(name)
    if not found:
        return {"ok": False, "action": "open_app", "name": normalize(name),
                "dry_run": dry_run, "message": f"'{name}' naam ki app nahi mili"}
    plan = {"ok": True, "action": "open_app", **found, "dry_run": dry_run,
            "message": f"{found['name']} khul raha hai"}
    if dry_run:
        return plan
    if not IS_WINDOWS:
        return {**plan, "ok": False, "message": "Ye sirf Windows par chalta hai"}
    try:
        if found["kind"] in ("url", "protocol"):
            os.startfile(found["target"])  # noqa: S606 - Windows only, guard upar hai
        else:
            subprocess.Popen([found["target"]], shell=False)
    except OSError as exc:
        # exe PATH mein na ho to shell se try karo (App Paths wahan milta hai)
        try:
            subprocess.Popen(f'start "" "{found["target"]}"', shell=True)
        except OSError:
            return {**plan, "ok": False, "message": f"{found['name']} nahi khula: {exc}"}
    return plan


def start_menu_dirs() -> list[Path]:
    """Start Menu ke folders (Windows par). Linux par khaali list."""
    if not IS_WINDOWS:
        return []
    dirs = []
    for env in ("APPDATA", "ProgramData"):
        base = os.environ.get(env)
        if base:
            dirs.append(Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs")
    return [d for d in dirs if d.is_dir()]


def scan_start_menu(extra_dirs: list[Path] | None = None) -> dict[str, str]:
    """Start Menu ke .lnk shortcuts scan karke {naam: path} banao.

    Windows ke baghair khaali dict (extra_dirs tests ke liye diye ja sakte hain).
    """
    roots = extra_dirs if extra_dirs is not None else start_menu_dirs()
    found: dict[str, str] = {}
    for root in roots:
        if not Path(root).is_dir():
            continue
        for path in Path(root).rglob("*"):
            if path.is_file() and path.suffix.lower() in (".lnk", ".url", ".exe"):
                found.setdefault(path.stem.strip().lower(), str(path))
    return found


def all_app_names() -> list[str]:
    return sorted(APPS)
