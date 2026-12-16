"""Browser kaam URL se: search, WhatsApp Web, Gmail, Maps, Translate, shopping.

URL banana hamesha safe hai (koi network nahi). open_url dry_run=True par
sirf plan deta hai; asal mein kholna ho to dry_run=False (webbrowser stdlib).
"""
from __future__ import annotations

import webbrowser
from urllib.parse import quote, quote_plus

# Bookmark sites: chhota naam -> URL
BOOKMARKS: dict[str, str] = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "whatsapp web": "https://web.whatsapp.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "tiktok": "https://www.tiktok.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "github": "https://github.com",
    "chatgpt": "https://chatgpt.com",
    "gemini": "https://gemini.google.com",
    "claude": "https://claude.ai",
    "drive": "https://drive.google.com",
    "google drive": "https://drive.google.com",
    "docs": "https://docs.google.com",
    "sheets": "https://sheets.google.com",
    "maps": "https://maps.google.com",
    "google maps": "https://maps.google.com",
    "translate": "https://translate.google.com",
    "daraz": "https://www.daraz.pk",
    "amazon": "https://www.amazon.com",
    "shopify": "https://www.shopify.com",
    "canva": "https://www.canva.com",
    "netflix": "https://www.netflix.com",
    "linkedin": "https://www.linkedin.com",
    "fiverr": "https://www.fiverr.com",
    "upwork": "https://www.upwork.com",
    "olx": "https://www.olx.com.pk",
    "wikipedia": "https://en.wikipedia.org",
    "news": "https://news.google.com",
    "weather": "https://www.google.com/search?q=weather",
}

_SEARCH_URLS = {
    "google": "https://www.google.com/search?q={q}",
    "youtube": "https://www.youtube.com/results?search_query={q}",
    "bing": "https://www.bing.com/search?q={q}",
    "duckduckgo": "https://duckduckgo.com/?q={q}",
    "daraz": "https://www.daraz.pk/catalog/?q={q}",
    "amazon": "https://www.amazon.com/s?k={q}",
    "facebook": "https://www.facebook.com/search/top?q={q}",
    "github": "https://github.com/search?q={q}",
    "wikipedia": "https://en.wikipedia.org/w/index.php?search={q}",
    "olx": "https://www.olx.com.pk/items/q-{q}",
    "maps": "https://www.google.com/maps/search/{q}",
    "google maps": "https://www.google.com/maps/search/{q}",
    "images": "https://www.google.com/search?tbm=isch&q={q}",
    "videos": "https://www.youtube.com/results?search_query={q}",
}


def search_url(engine: str, query: str) -> str:
    """Engine + query -> search URL. Na-maloom engine google ban jata hai."""
    template = _SEARCH_URLS.get((engine or "google").strip().lower(),
                                _SEARCH_URLS["google"])
    # Maps/OLX path mein query hai, wahan + ki jagah %20 / - behtar hai
    if "{q}" in template and "/search/" in template:
        return template.format(q=quote((query or "").strip()))
    if "olx" in template:
        return template.format(q=quote((query or "").strip().replace(" ", "-")))
    return template.format(q=quote_plus((query or "").strip()))


def google_search_url(query: str) -> str:
    return search_url("google", query)


def youtube_search_url(query: str) -> str:
    return search_url("youtube", query)


def daraz_search_url(query: str) -> str:
    return search_url("daraz", query)


def amazon_search_url(query: str) -> str:
    return search_url("amazon", query)


def maps_search_url(query: str) -> str:
    return search_url("maps", query)


def whatsapp_web_url(phone: str = "", text: str = "") -> str:
    """WhatsApp Web; number diya ho to seedha us chat par (number digits only)."""
    digits = "".join(ch for ch in (phone or "") if ch.isdigit())
    if not digits:
        return "https://web.whatsapp.com"
    url = f"https://web.whatsapp.com/send?phone={digits}"
    if text:
        url += f"&text={quote(text)}"
    return url


def gmail_compose_url(to: str = "", subject: str = "", body: str = "") -> str:
    url = "https://mail.google.com/mail/?view=cm&fs=1"
    if to:
        url += f"&to={quote(to)}"
    if subject:
        url += f"&su={quote(subject)}"
    if body:
        url += f"&body={quote(body)}"
    return url


def translate_url(text: str, target: str = "ur", source: str = "auto") -> str:
    """Google Translate URL. Default target Urdu (ur); 'en' English ke liye."""
    return ("https://translate.google.com/?sl=" + quote(source)
            + "&tl=" + quote(target) + "&text=" + quote(text or "") + "&op=translate")


def bookmark_url(name: str) -> str | None:
    """Bookmark naam -> URL; naam domain jaisa ho to https laga do; warna None."""
    key = (name or "").strip().lower()
    if key in BOOKMARKS:
        return BOOKMARKS[key]
    if key.startswith(("http://", "https://")):
        return key
    if "." in key and " " not in key:
        return "https://" + key
    return None


def open_url(url: str, dry_run: bool = True) -> dict:
    plan = {"ok": bool(url), "action": "open_url", "url": url, "dry_run": dry_run,
            "message": f"Browser mein khul raha hai: {url}" if url else "URL khaali hai"}
    if dry_run or not url:
        return plan
    try:
        opened = webbrowser.open(url)
    except Exception as exc:  # webbrowser kabhi kabhi ajeeb error deta hai
        return {**plan, "ok": False, "message": f"Browser nahi khula: {exc}"}
    return {**plan, "ok": bool(opened)}


def open_search(engine: str, query: str, dry_run: bool = True) -> dict:
    url = search_url(engine, query)
    result = open_url(url, dry_run=dry_run)
    result.update({"action": "search", "engine": (engine or "google").strip().lower(),
                   "query": query})
    return result


def open_bookmark(name: str, dry_run: bool = True) -> dict:
    url = bookmark_url(name)
    if url is None:
        return {"ok": False, "action": "open_bookmark", "name": name,
                "dry_run": dry_run, "message": f"'{name}' site nahi mili"}
    result = open_url(url, dry_run=dry_run)
    result.update({"action": "open_bookmark", "name": name.strip().lower()})
    return result
