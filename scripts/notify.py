"""Envoie la vidéo du calendrier de l'Avent du jour par WhatsApp (CallMeBot).

Lit feed.xml, cherche « case N » (N = jour du mois, Europe/Zurich),
envoie un seul message par jour, pas avant 07:00, et note l'envoi dans notified.txt.
"""
import os, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Zurich")
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
STATE = "notified.txt"


def stop(msg):
    """Fin normale (sans erreur) : rien à envoyer."""
    print(msg)
    sys.exit(0)


now = datetime.now(TZ)
today = now.date().isoformat()
day = now.day

if now.month != 12 or day > 24:
    stop("Hors période de l'Avent.")
if now.hour < 7 and os.environ.get("FORCE") != "1":
    stop("Avant 7h : pas de message.")
if os.path.exists(STATE) and today in open(STATE).read().split():
    stop("Déjà envoyé aujourd'hui.")

phone, apikey = os.environ.get("CALLMEBOT_PHONE"), os.environ.get("CALLMEBOT_APIKEY")
if not phone or not apikey:
    stop("Secrets CALLMEBOT_PHONE / CALLMEBOT_APIKEY absents : rien envoyé.")

pattern = re.compile(rf"\bcase\s*{day}(?!\d)", re.IGNORECASE)
match = None
for e in ET.parse("feed.xml").getroot().findall("a:entry", NS):
    title = e.find("a:title", NS).text or ""
    published = datetime.fromisoformat(e.find("a:published", NS).text).astimezone(TZ)
    if pattern.search(title) and published.month == 12:
        match = (title, e.find("yt:videoId", NS).text, published)
        break

if not match:
    stop(f"Case {day} pas encore publiée.")

title, vid, published = match
url = f"https://www.youtube.com/watch?v={vid}"
text = (f"🎄 *Calendrier de l'Avent – Jour {day:02d}*\n"
        f"{title}\n"
        f"Publiée à {published:%H:%M}\n\n{url}")
api = "https://api.callmebot.com/whatsapp.php?" + urllib.parse.urlencode(
    {"phone": phone, "apikey": apikey, "text": text})
with urllib.request.urlopen(api, timeout=60) as r:
    body = r.read().decode("utf-8", "replace")
if r.status != 200 or "error" in body.lower():
    sys.exit(f"Échec CallMeBot ({r.status}) : {body[:300]}")

with open(STATE, "a") as f:
    f.write(today + "\n")
print(f"Envoyé : jour {day} → {url}")
