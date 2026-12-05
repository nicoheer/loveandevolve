#!/usr/bin/env python3
"""Erzeugt die englische Version (loveandevolve.space) aus index.html.
Aufruf: python3 tools/build_en.py <zielordner>"""
import sys, os, shutil, re
SRC = os.path.join(os.path.dirname(__file__), '..')
OUT = sys.argv[1]
p = open(os.path.join(SRC, 'index.html'), encoding='utf-8').read()

# (deutsch, englisch, erwartete Anzahl oder None = mindestens 1)
T = [
 ('<html lang="de"', '<html lang="en"', 1),
 ('Eine gemeinsame Reise. Bist du dabei?', 'A journey together. Are you in?', None),
 ('https://loveandevolve.ch/thumb.png?v=20261202b', 'https://loveandevolve.space/thumb.png?v=20261203', 1),
 ('<meta property="og:url" content="https://loveandevolve.ch/">', '<meta property="og:url" content="https://loveandevolve.space/">', 1),
 ("'https://loveandevolve.ch/s/'", "'https://loveandevolve.space/s/'", 1),
 ('href="https://loveandevolve.ch/" aria-label', 'href="https://loveandevolve.space/" aria-label', 1),
 ('>Playlist auf Spotify<', '>Playlist on Spotify<', None),
 ('href="LOVE_EVOLVE_Tabelle_2026-12-02.xlsx" download="LOVE_EVOLVE_Tabelle_2026-12-02.xlsx">Als Tabelle<',
  'href="LOVE_EVOLVE_Playlist.xlsx" download="LOVE_EVOLVE_Playlist.xlsx">As spreadsheet<', 1),
 ('>Reise starten<', '>Start the journey<', 1),
 ('data-t="oder selbst scrollen">oder selbst wischen<', 'data-t="or scroll yourself">or swipe yourself<', 1),
 ('>Zurück zum Anfang<', '>Back to the beginning<', 1),
 ('Willkommen zu&nbsp;Hause.', 'Welcome&nbsp;home.', 1),
 ('Gibt es ein Lied, das du der Reise hinzufügen&nbsp;möchtest?', 'Is there a song you would like to add to the&nbsp;journey?', 1),
 ('aria-label="Titel oder Interpret" placeholder="Titel oder Interpret"', 'aria-label="Title or artist" placeholder="Title or artist"', 1),
 ('enterkeyhint="send"><button type="submit">Senden</button>', 'enterkeyhint="send"><button type="submit">Send</button>', 1),
 ('<button id="sgn" type="button">Nein, danke</button>', '<button id="sgn" type="button">No, thanks</button>', 1),
 ('Teile die Reise mit einer Person, die dir viel&nbsp;bedeutet.</p><div class="sgb"><button id="sgsh" type="button">Teilen</button><button id="sgw" type="button">Weiter</button>', 'Share the journey with someone who means a lot to&nbsp;you.</p><div class="sgb"><button id="sgsh" type="button">Share</button><button id="sgw" type="button">Continue</button>', 1),
 ('<button id="mysp" type="button">Anhören</button>', '<button id="mysp" type="button">Listen</button>', 1),
 ('aria-label="Deine Auswahl"', 'aria-label="Your selection"', 1),
 ('Tippe Treffer an, um sie auszuwählen – bis zu 5&nbsp;Songs.', 'Tap results to select them – up to 5&nbsp;songs.', 1),
 ("'✓ schon dabei · '", "'✓ already in · '", 1),
 ("pk?'✓ ausgewählt':'+ neu'", "pk?'✓ selected':'+ new'", 1),
 ("aria-label=\"Entfernen\">×", "aria-label=\"Remove\">×", 1),
 ("sgPick.length+' Songs senden':'Senden'", "'Send '+sgPick.length+' songs':'Send'", 1),
 ("'«'+t.name+'» ist schon Teil der Reise.'", "'“'+t.name+'” is already part of the journey.'", 1),
 ("'Höchstens 5 Songs auf einmal.'", "'Up to 5 songs at a time.'", 1),
 ("'Danke! '+ok+' Songs reisen ab jetzt mit. ♥'", "'Thank you! '+ok+' songs are joining the journey. ♥'", 1),
 ("'Danke! Dein Lied reist ab jetzt mit. ♥'", "'Thank you! Your song is joining the journey. ♥'", 1),
 ("(ok>1?'Sie finden':'Es findet')+' in den nächsten Stunden '+(ok>1?'ihren':'seinen')+' Platz in der Reise.'", "(ok>1?'They will find their':'It will find its')+' place in the journey within the next few hours.'", 1),
 ("' hat nicht geklappt.)'", "' did not work.)'", 1),
 ("'Danke fürs Teilen! ♥'", "'Thank you for sharing! ♥'", 1),
 ("'Link kopiert. Danke fürs Teilen! ♥'", "'Link copied. Thank you for sharing! ♥'", 1),
 ("'Dein Lied <b>'+sugEsc(s[0])+'</b> von '+sugEsc(s[1].split(',')[0])+' ist jetzt Teil der Reise, in der Phase <b>«'+sugEsc(c.n)+'»</b>.'", "'Your song <b>'+sugEsc(s[0])+'</b> by '+sugEsc(s[1].split(',')[0])+' is now part of the journey, in the phase <b>“'+sugEsc(c.n)+'”</b>.'", 1),
 ("'Schreib einen Titel oder Interpreten.'", "'Type a title or an artist.'", 1),
 ("SGM.textContent='Sende …'", "SGM.textContent='Sending …'", 1),
 ("'Das hat leider nicht geklappt.'", "'Sorry, that did not work.'", 1),
 ('Was hat dich hierher gebracht?', 'What brought you here?', 1),
 ('Deine Antwort', 'Your answer', 2),
 ('aria-label="Frage schliessen"', 'aria-label="Close question"', 1),
 # Gefühle
 ('aria-label="Angst &amp; Zweifel, Einsamkeit &amp; Trauer, Wut &amp; Mut, Hoffnung &amp; Heilung, Freiheit &amp; Lust, Liebe &amp; Freude, Dankbarkeit &amp; Geborgenheit"',
  'aria-label="Fear &amp; Doubt, Loneliness &amp; Grief, Anger &amp; Courage, Hope &amp; Healing, Freedom &amp; Desire, Love &amp; Joy, Gratitude &amp; Belonging"', 1),
 ('>Angst&nbsp;', '>Fear&nbsp;', 1), ('<br>Zweifel<', '<br>Doubt<', 1),
 ('>Einsamkeit&nbsp;', '>Loneliness&nbsp;', 1), ('<br>Trauer<', '<br>Grief<', 1),
 ('>Wut&nbsp;', '>Anger&nbsp;', 1), ('<br>Mut<', '<br>Courage<', 1),
 ('>Hoffnung&nbsp;', '>Hope&nbsp;', 1), ('<br>Heilung<', '<br>Healing<', 1),
 ('>Liebe&nbsp;', '>Love&nbsp;', 1), ('<br>Freude<', '<br>Joy<', 1),
 ('>Freiheit&nbsp;', '>Freedom&nbsp;', 1), ('<br>Lust<', '<br>Desire<', 1),
 ('>Dankbarkeit&nbsp;', '>Gratitude&nbsp;', 1), ('<br>Geborgenheit<', '<br>Belonging<', 1),
 # Kapitel
 ('{n:"Prolog",s:"Mit gebrochenen Flügeln."', '{n:"Prologue",s:"With broken wings."', 1),
 ('{n:"Im falschen System",s:"Zu lange klein gehalten."', '{n:"In the wrong system",s:"Kept small for too long."', 1),
 ('{n:"Tiefpunkt",s:"Ganz unten."', '{n:"Rock bottom",s:"All the way down."', 1),
 ('{n:"Es reicht",s:"Nein."', '{n:"Enough",s:"No."', 1),
 ('{n:"Heilung",s:"Das Licht kommt zurück."', '{n:"Healing",s:"The light comes back."', 1),
 ('{n:"Liebe dich, wie du bist",s:"Genau so."', '{n:"Love yourself as you are",s:"Just like this."', 1),
 ('{n:"Neue Wege",s:"Aufbruch."', '{n:"New paths",s:"Setting out."', 1),
 ('{n:"Nach Hause kommen",s:"Angekommen."', '{n:"Coming home",s:"Arrived."', 1),
 # Infoseite
 ('Diese Webseite wurde mit so viel KI wie nötig und mit so wenig KI wie möglich erstellt.',
  'This website was made with as much AI as necessary and as little AI as possible.', 1),
 ('Sie ist nicht perfekt und entwickelt sich<br>ständig weiter, so wie das Leben.',
  'It isn’t perfect and keeps<br>evolving, just like life.', 1),
 ('Teile sie mit einer Person,<br>die dir viel bedeutet.', 'Share it with someone<br>who means a lot to you.', 1),
 ('In Liebe, für N', 'With love, for N', 1),
 ('>Schreib mir eine Nachricht<', '>Send me a message<', 1),
 ('<span>Deine Nachricht</span>', '<span>Your message</span>', 1),
 ('<i>(freiwillig)</i>', '<i>(optional)</i>', 1),
 ('<span>E-Mail <i>(falls du eine Antwort möchtest)</i></span>', '<span>Email <i>(if you would like a reply)</i></span>', 1),
 ('id="kx">Abbrechen<', 'id="kx">Cancel<', 1),
 ('id="ks">Senden<', 'id="ks">Send<', 1),
 ("'Bitte schreib zuerst eine Nachricht.'", "'Please write a message first.'", 1),
 ("'Sende …'", "'Sending …'", 1),
 ("'Keine Verbindung. Versuch es später nochmals.'", "'No connection. Please try again later.'", 2),
 ("'Danke! Deine Nachricht ist angekommen.'", "'Thank you! Your message has arrived.'", 1),
 ("'Das hat leider nicht geklappt. Versuch es später nochmals.'", "'Sorry, that did not work. Please try again later.'", 1),
 ('aria-label="Über diese Webseite"', 'aria-label="About this website"', None),
 ("aria-label','Schliessen'", "aria-label','Close'", None),
 # Labels / ARIA
 ('aria-label="Auf Spotify hören"', 'aria-label="Listen on Spotify"', None),
 ('aria-label="Auf YouTube hören"', 'aria-label="Listen on YouTube"', None),
 ('aria-label="Auf Tidal, Apple Music und weiteren Diensten hören"', 'aria-label="Listen on Tidal, Apple Music and more"', None),
 ('title="Tidal · Apple Music · mehr"', 'title="Tidal · Apple Music · more"', None),
 ('aria-label="Diesen Song auf LOVE &amp; EVOLVE teilen" title="Teilen"', 'aria-label="Share this song on LOVE &amp; EVOLVE" title="Share"', 1),
 ('Herz geben', 'Give a heart', None),
 ('Hörproben ausschalten', 'Turn previews off', None),
 ('Hörproben einschalten', 'Turn previews on', None),
 ('"Hörproben"', '"Previews"', None),
 ('Titel oder Interpret suchen', 'Search title or artist', None),
 ('Titel oder Interpret', 'Title or artist', None),
 ('Song suchen', 'Search songs', None),
 ('Song wählen', 'Choose song', None),
 ('"Treffer"', '"Results"', None),
 ('Kein Treffer', 'No results', None),
 ("' von '", "' of '", None),
 ('aria-label="Schliessen"', 'aria-label="Close"', None),
 ("'Herz gegeben'", "'Heart given'", None),
 ("'Suche schliessen'", "'Close search'", None),
 ("'Link kopiert'", "'Link copied'", 1),
 ("'Link kopieren:'", "'Copy link:'", None),
]
for de, en, n in T:
    c = p.count(de)
    if c == 0 or (n is not None and c != n):
        sys.exit(f'FEHLER: "{de}" {c}x gefunden (erwartet {n})')
    p = p.replace(de, en)
# Restprüfung auf Umlaute ausserhalb der Songdaten
rest = re.sub(r'const S=\[.*?\]\];', '', p, flags=re.S)
rest = re.sub(r'\.replace\(/ß/g[^)]*\)', '', rest)
left = sorted(set(re.findall(r'[^\s<>"\'`]*[äöüÄÖÜ][^\s<>"\'`]*', rest)))
if left:
    print('Hinweis, noch deutsche Wörter?', left)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(p)
for f in sorted(x for x in os.listdir(SRC) if re.fullmatch(r's\d+\.webp', x)):
    shutil.copy(os.path.join(SRC, f), OUT)
for f in os.listdir(os.path.join(SRC, 'tools', 'en')):
    shutil.copy(os.path.join(SRC, 'tools', 'en', f), OUT)
open(os.path.join(OUT, 'CNAME'), 'w').write('loveandevolve.space')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import song_pages
song_pages.build(OUT, p, 'en', 'loveandevolve.space')
print('ok ->', OUT)
