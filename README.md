# luisier-avent-youtube

Pendant l'Avent (1er–24 décembre), un workflow GitHub Actions tourne chaque heure :

1. copie le flux RSS YouTube de la chaîne Luisier Affineur (`UCHZ9htxKCs-a-cxvNWwJPmw`) dans `feed.xml` ;
2. cherche la vidéo « case N » du jour (heure de Zurich) ;
3. l'envoie une seule fois par jour sur Telegram, pas avant 7h (`notified.txt` garde la trace des envois).

Secrets requis : `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
Test : Actions → « Flux YouTube Avent » → Run workflow, cocher « Envoyer même avant 7h ».
