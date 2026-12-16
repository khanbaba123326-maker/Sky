"""Example plugin — apni command banana seekho.

Is file ko copy karke plugins/ mein nayi file banao, pattern aur jawab
badal do. Jay start hotay waqt plugins/ ki saari .py files load kar leta
hai (jay_tez/plugins.py dekho).

Handler ko (text, match) milta hai. match.groups() se pattern ke hisse
milte hain — neeche "mera naam X hai" mein naam waisa hi nikala hai.
"""

def salaam(text, match):
    return "Wa alaikum assalam! Bolo, kya karna hai?"


def naam(text, match):
    naam = match.group(1).strip().title()
    return f"Khush aamdeed {naam}! Yaad rakh liya."


def register(registry):
    registry.register(
        r"^(salaam|assalam o alaikum|assalamualaikum|hello jay)\b.*",
        salaam, name="salaam", description="Salaam ka jawab")
    registry.register(
        r"^mera naam (.+?) hai$",
        naam, name="mera-naam", description="Naam sun kar khush aamdeed")
