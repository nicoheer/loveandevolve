#!/usr/bin/env python3
"""Vorschauseiten pro Song (/s/<spotify-id>.html) für schöne Link-Vorschauen beim Teilen.

Jede Seite enthält Titel, Interpret, Phase und das Albumcover als Vorschau (og:image)
und leitet Besucher sofort zur Reise weiter (/?song=<id>).

Aufruf:
  python3 tools/song_pages.py covers          # fehlende Cover-IDs von Spotify holen (tools/covers.json)
  python3 tools/song_pages.py build <ordner>  # Seiten für die deutsche Seite erzeugen
build_en.py ruft build() für die englische Seite auf.
"""
import html as H, json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
COVERS = os.path.join(ROOT, 'tools', 'covers.json')

TXT = {
    'de': {'phase': 'Phase {k} von 7', 'song': 'Song {i} von {n} auf der Reise LOVE & EVOLVE.', 'open': 'Zur Reise'},
    'en': {'phase': 'Phase {k} of 7', 'song': 'Song {i} of {n} on the LOVE & EVOLVE journey.', 'open': 'Open the journey'},
}


def songs_and_chapters(page):
    S = json.loads(re.search(r'const S=(\[.*?\]\]);', page, re.S).group(1))
    CH = re.findall(r'\{n:"([^"]*)",s:"([^"]*)"', page)
    return S, CH


def load_covers():
    try:
        return json.load(open(COVERS, encoding='utf-8'))
    except Exception:
        return {}


def fill_covers(page, limit=2000):
    S, _ = songs_and_chapters(page)
    cov = load_covers()
    miss = [s[3] for s in S if s[3] not in cov][:limit]
    print(f'Cover fehlen: {len(miss)}')
    for k, tid in enumerate(miss, 1):
        url = 'https://open.spotify.com/oembed?url=' + urllib.parse.quote('https://open.spotify.com/track/' + tid)
        for t in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                j = json.loads(urllib.request.urlopen(req, timeout=20).read())
                m = re.search(r'(ab67616d[0-9a-f]{32})', j.get('thumbnail_url') or '')
                if m:
                    img = m.group(1)
                    cov[tid] = 'ab67616d0000b273' + img[16:]  # 640 px
                break
            except Exception as e:
                time.sleep(2 + 3 * t)
        if k % 50 == 0:
            print(f'  {k}/{len(miss)}')
            json.dump(cov, open(COVERS, 'w', encoding='utf-8'), separators=(',', ':'), sort_keys=True)
        time.sleep(0.25)
    json.dump(cov, open(COVERS, 'w', encoding='utf-8'), separators=(',', ':'), sort_keys=True)
    print(f'Cover vorhanden: {sum(1 for s in S if s[3] in cov)}/{len(S)}')


def build(out, page, lang='de', domain='loveandevolve.ch'):
    S, CH = songs_and_chapters(page)
    cov = load_covers()
    T = TXT[lang]
    d = os.path.join(out, 's')
    os.makedirs(d, exist_ok=True)
    keep, wrote = set(), 0
    n = len(S)
    for i, s in enumerate(S):
        title, artist, ch, tid = s[0], s[1], s[2] or 0, s[3]
        cname, csub = CH[ch] if ch < len(CH) else ('', '')
        ph = (cname + ': ' + csub) if ch == 0 else (T['phase'].format(k=ch) + ' · ' + cname + ': ' + csub)
        desc = ph + ' ' + T['song'].format(i=i + 1, n=n)
        img = f'https://i.scdn.co/image/{cov[tid]}' if tid in cov else f'https://{domain}/thumb.png'
        size = '<meta property="og:image:width" content="640"><meta property="og:image:height" content="640">' if tid in cov else '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
        e = lambda x: H.escape(x, quote=True)
        target = f'/?song={tid}'
        doc = (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
               f'<meta name="viewport" content="width=device-width,initial-scale=1">'
               f'<title>{e(title)} – {e(artist)} · LOVE &amp; EVOLVE</title>'
               f'<meta name="description" content="{e(desc)}">'
               f'<meta property="og:site_name" content="LOVE &amp; EVOLVE">'
               f'<meta property="og:title" content="{e(title)} – {e(artist)}">'
               f'<meta property="og:description" content="{e(desc)}">'
               f'<meta property="og:type" content="website">'
               f'<meta property="og:url" content="https://{domain}/s/{tid}">'
               f'<meta property="og:image" content="{img}">{size}'
               f'<meta name="twitter:card" content="summary">'
               f'<meta name="robots" content="noindex,follow">'
               f'<link rel="canonical" href="https://{domain}/">'
               f'<meta http-equiv="refresh" content="0;url={target}">'
               f'<script>location.replace("{target}")</script>'
               f'</head><body style="font-family:Inter,system-ui,sans-serif;padding:40px 24px">'
               f'<p><a href="{target}">{T["open"]}: {e(title)} – {e(artist)}</a></p></body></html>\n')
        fn = os.path.join(d, tid + '.html')
        keep.add(tid + '.html')
        try:
            if open(fn, encoding='utf-8').read() == doc:
                continue
        except Exception:
            pass
        open(fn, 'w', encoding='utf-8').write(doc)
        wrote += 1
    gone = [f for f in os.listdir(d) if f.endswith('.html') and f not in keep]
    for f in gone:
        os.remove(os.path.join(d, f))
    print(f'Vorschauseiten: {len(keep)} ({wrote} neu/geändert, {len(gone)} entfernt, {sum(1 for s in S if s[3] in cov)} mit Cover)')


if __name__ == '__main__':
    page = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    if sys.argv[1:2] == ['covers']:
        fill_covers(page)
    elif sys.argv[1:2] == ['build']:
        build(sys.argv[2] if len(sys.argv) > 2 else ROOT, page)
    else:
        print(__doc__)
