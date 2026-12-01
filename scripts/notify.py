"""Envoie la vidéo du calendrier de l'Avent du jour par Telegram.

Lit feed.xml, cherche « case N » (N = jour du mois, Europe/Zurich),
envoie un seul message par jour, pas avant 07:00, et note l'envoi dans notified.txt.
"""
import html, json, os, re, sys, urllib.error, urllib.parse, urllib.request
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

token, chat_id = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
if not token or not chat_id:
    stop("Secrets TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID absents : rien envoyé.")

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
text = (f"🎄 <b>Calendrier de l'Avent – Jour {day:02d}</b>\n"
        f"{html.escape(title)}\n"
        f"Publiée à {published:%H:%M}\n\n{url}")
data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "parse_mode": "HTML"}).encode()
req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        resp = json.load(r)
except urllib.error.HTTPError as e:
    sys.exit(f"Échec Telegram ({e.code}) : {e.read().decode('utf-8', 'replace')[:300]}")
if not resp.get("ok"):
    sys.exit(f"Échec Telegram : {resp}")

with open(STATE, "a") as f:
    f.write(today + "\n")
print(f"Envoyé : jour {day} → {url}")
