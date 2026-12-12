"""Envoie la vidéo du calendrier de l'Avent du jour par Telegram.

Lit feed.xml, cherche « case N » (N = jour du mois, Europe/Zurich),
envoie un seul message par jour, pas avant 07:00, et note l'envoi dans notified.txt.
"""
import html, json, os, re, sys, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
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

MNS = {"m": "http://search.yahoo.com/mrss/"}
this_day = re.compile(rf"\b(case|jour)\s*{day}(?!\d)|\b{day}\s*/\s*24\b", re.IGNORECASE)
any_day = re.compile(r"\b(case|jour)\s*(\d{1,2})(?!\d)", re.IGNORECASE)
advent = re.compile(r"avent|calendrier", re.IGNORECASE)

entries = []
for e in ET.parse("feed.xml").getroot().findall("a:entry", NS):
    title = e.find("a:title", NS).text or ""
    desc_el = e.find("m:group/m:description", MNS)
    desc = (desc_el.text if desc_el is not None else "") or ""
    published = datetime.fromisoformat(e.find("a:published", NS).text).astimezone(TZ)
    link = e.find("a:link", NS).get("href", "")
    entries.append((title, desc, published, e.find("yt:videoId", NS).text, "/shorts/" in link))


def mentions_other_day(text):
    return any(int(m.group(2)) != day for m in any_day.finditer(text))


# 1) « case N » / « jour N » dans le titre ; 2) dans la description ;
# 3) vidéo publiée aujourd'hui (ou dans l'heure avant minuit) qui parle de l'Avent sans citer un autre jour.
# À critère égal, la vidéo longue passe avant le Short.
rules = [
    lambda t, d, p: this_day.search(t),
    lambda t, d, p: this_day.search(d) and not mentions_other_day(t),
    lambda t, d, p: (p + timedelta(hours=1)).date() == now.date() and advent.search(t + " " + d)
    and not mentions_other_day(t + " " + d),
]
match = None
for rule in rules:
    found = [x for x in entries if x[2].year == now.year and x[2].month == 12 and rule(x[0], x[1], x[2])]
    if found:
        found.sort(key=lambda x: (x[4], -x[2].timestamp()))
        title, _, published, vid, _ = found[0]
        match = (title, vid, published)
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
