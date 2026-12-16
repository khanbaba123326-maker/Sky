"""File/folder kaam: kholo, dhoondo, banao, copy/move, recent, recycle bin.

Hifazat ke usool:
- Delete bilkul nahi hai is module mein.
- Har function dry_run support karta hai; dry_run=True par sirf plan banta hai.
- Copy/move bina confirm=True ke asal mein nahi hota (dry_run ke ilawa).
- Maujooda file par overwrite nahi hota jab tak overwrite=True na ho.
Sirf stdlib; Windows-only kholna sys.platform guard ke peeche hai.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

IS_WINDOWS = sys.platform.startswith("win")

_FOLDER_NAMES = {
    "downloads": "Downloads", "download": "Downloads",
    "documents": "Documents", "document": "Documents", "docs": "Documents",
    "desktop": "Desktop", "pictures": "Pictures", "picture": "Pictures",
    "photos": "Pictures", "images": "Pictures",
    "music": "Music", "videos": "Videos", "video": "Videos",
    "home": "", "user": "", "profile": "",
}


def known_folders(home: Path | None = None) -> dict[str, Path]:
    """Mashhoor folders ke path (jo maujood hon ya na hon, path phir bhi milta hai)."""
    base = Path(home) if home else Path.home()
    out: dict[str, Path] = {}
    for key, sub in _FOLDER_NAMES.items():
        out[key] = base / sub if sub else base
    return out


def folder_path(name: str, home: Path | None = None) -> Path | None:
    """'downloads' jaisa naam ya seedha path -> Path. Na mile to None."""
    key = (name or "").strip().lower()
    folders = known_folders(home)
    if key in folders:
        return folders[key]
    candidate = Path(os.path.expandvars(os.path.expanduser(name.strip())))
    if candidate.is_absolute() or candidate.exists():
        return candidate
    return None


def _open_path(path: Path) -> None:
    if IS_WINDOWS:
        os.startfile(str(path))  # noqa: S606 - guard upar hai
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def open_folder(name: str, dry_run: bool = True, home: Path | None = None) -> dict:
    path = folder_path(name, home)
    if path is None:
        return {"ok": False, "action": "open_folder", "name": name, "dry_run": dry_run,
                "message": f"'{name}' folder nahi mila"}
    plan = {"ok": True, "action": "open_folder", "name": name.strip().lower(),
            "path": str(path), "exists": path.is_dir(), "dry_run": dry_run,
            "message": f"{path} khul raha hai"}
    if dry_run:
        return plan
    if not path.is_dir():
        return {**plan, "ok": False, "message": f"Folder maujood nahi: {path}"}
    try:
        _open_path(path)
    except OSError as exc:
        return {**plan, "ok": False, "message": f"Folder nahi khula: {exc}"}
    return plan


def search_files(query: str, root: Path | None = None, limit: int = 20,
                 home: Path | None = None) -> list[dict]:
    """Naam mein query wali files dhoondo (case-insensitive), limit tak.

    Default root: home folder. Chhupe hue (dot) folders skip hote hain
    taake search tez rahe.
    """
    q = (query or "").strip().lower()
    if not q or limit <= 0:
        return []
    base = Path(root) if root else (Path(home) if home else Path.home())
    if not base.is_dir():
        return []
    results: list[dict] = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fname in filenames:
            if q in fname.lower():
                p = Path(dirpath) / fname
                try:
                    size = p.stat().st_size
                except OSError:
                    size = -1
                results.append({"name": fname, "path": str(p), "size": size})
                if len(results) >= limit:
                    return results
    return results


def make_folder(name: str, parent: str | Path | None = None,
                dry_run: bool = True, home: Path | None = None) -> dict:
    """Naya folder banao. Parent naam ('downloads') ya path ho sakta hai."""
    clean = (name or "").strip().strip("/\\")
    if not clean or clean in (".", ".."):
        return {"ok": False, "action": "make_folder", "dry_run": dry_run,
                "message": "Folder ka naam sahi nahi"}
    if parent is None:
        base = Path(home) if home else Path.home()
    elif isinstance(parent, Path):
        base = parent
    else:
        base = folder_path(parent, home) or Path(parent)
    target = base / clean
    plan = {"ok": True, "action": "make_folder", "path": str(target),
            "exists": target.is_dir(), "dry_run": dry_run,
            "message": f"Folder banega: {target}"}
    if dry_run:
        return plan
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {**plan, "ok": False, "message": f"Folder nahi bana: {exc}"}
    return {**plan, "exists": True, "message": f"Folder ban gaya: {target}"}


def _transfer(action: str, src: str | Path, dst: str | Path, confirm: bool,
              dry_run: bool, overwrite: bool) -> dict:
    source, dest = Path(src), Path(dst)
    if dest.is_dir():
        dest = dest / source.name
    plan = {"ok": True, "action": action, "src": str(source), "dst": str(dest),
            "dry_run": dry_run, "needs_confirm": False,
            "message": f"{source} -> {dest}"}
    if not source.exists():
        return {**plan, "ok": False, "message": f"File maujood nahi: {source}"}
    if dest.exists() and not overwrite:
        return {**plan, "ok": False,
                "message": f"Manjil par file pehle se hai, overwrite nahi karunga: {dest}"}
    if dry_run:
        return plan
    if not confirm:
        return {**plan, "ok": False, "needs_confirm": True,
                "message": "Pehle confirm karo, phir ye kaam hoga"}
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if action == "copy_file":
            if source.is_dir():
                shutil.copytree(source, dest, dirs_exist_ok=overwrite)
            else:
                shutil.copy2(source, dest)
        else:
            shutil.move(str(source), str(dest))
    except OSError as exc:
        return {**plan, "ok": False, "message": f"Kaam nahi hua: {exc}"}
    verb = "copy ho gayi" if action == "copy_file" else "move ho gayi"
    return {**plan, "message": f"{source.name} {verb}: {dest}"}


def copy_file(src: str | Path, dst: str | Path, confirm: bool = False,
              dry_run: bool = True, overwrite: bool = False) -> dict:
    return _transfer("copy_file", src, dst, confirm, dry_run, overwrite)


def move_file(src: str | Path, dst: str | Path, confirm: bool = False,
              dry_run: bool = True, overwrite: bool = False) -> dict:
    return _transfer("move_file", src, dst, confirm, dry_run, overwrite)


def open_recycle_bin(dry_run: bool = True) -> dict:
    plan = {"ok": True, "action": "open_recycle_bin", "target": "shell:RecycleBinFolder",
            "dry_run": dry_run, "message": "Recycle Bin khul raha hai"}
    if dry_run:
        return plan
    if not IS_WINDOWS:
        return {**plan, "ok": False, "message": "Recycle Bin sirf Windows par khulta hai"}
    try:
        os.startfile("shell:RecycleBinFolder")  # noqa: S606 - guard upar hai
    except OSError as exc:
        return {**plan, "ok": False, "message": f"Recycle Bin nahi khula: {exc}"}
    return plan


def recent_files(limit: int = 10, home: Path | None = None,
                 folders: list[str] | None = None) -> list[dict]:
    """Downloads/Documents/Desktop/Pictures ki sab se nayi files, nayi pehle."""
    if limit <= 0:
        return []
    names = folders or ["downloads", "documents", "desktop", "pictures"]
    known = known_folders(home)
    found: list[dict] = []
    for name in names:
        folder = known.get(name.strip().lower())
        if not folder or not folder.is_dir():
            continue
        for entry in folder.iterdir():
            if entry.is_file() and not entry.name.startswith("."):
                try:
                    stat = entry.stat()
                except OSError:
                    continue
                found.append({"name": entry.name, "path": str(entry),
                              "size": stat.st_size, "modified": stat.st_mtime,
                              "folder": name.strip().lower()})
    found.sort(key=lambda item: item["modified"], reverse=True)
    return found[:limit]
