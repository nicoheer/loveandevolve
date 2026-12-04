#!/usr/bin/env python3
"""LOVE & EVOLVE: Playlist-Abgleich mit einem Exportify-CSV.

Aufruf:  python3 tools/sync_playlist.py import/<datei>.csv

Was passiert:
- Die Reihenfolge im CSV (= Reihenfolge der Spotify-Playlist) wird die Reihenfolge der Webseite.
- Bestehende Songs behalten Kapitel, Cover, Hörprobe und YouTube-Link.
- Neue Songs bekommen das Kapitel des Songs davor, Cover (ins Sprite), Hörprobe und YouTube-Link.
- Songs, die nicht mehr in der Playlist sind, verschwinden von der Webseite.
- Maximal 999 Songs.
- Die Tabellen (deutsch und englisch) werden neu geschrieben.
"""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request, datetime
from collections import Counter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
IDX = os.path.join(ROOT, 'index.html')
MAXN = 999
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'
T = 260  # Kachelgrösse im Sprite
G = 11   # 11 x 11 Kacheln pro Sprite


def get(url, tries=3):
    for t in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'de-CH,de;q=0.9,en;q=0.8'})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read()
        except Exception as e:
            if t == tries - 1:
                print('  ! Abruf fehlgeschlagen:', url, e)
                return None
            time.sleep(1.5 * (t + 1))


def clean(t):
    t = re.sub(r'\s*[\(\[]feat\.[^\)\]]*[\)\]]', '', t)
    t = re.sub(r'\s+-\s+[^-]*(Remaster|Acoustic|Live|Version|Edit|Mix)[^-]*$', '', t)
    return t.strip()


def read_csv(path):
    raw = open(path, 'rb').read().decode('utf-8-sig')
    rows = list(csv.DictReader(io.StringIO(raw)))
    if not rows:
        sys.exit('CSV ist leer.')
    keys = list(rows[0].keys())
    def col(*names):
        for k in keys:
            kl = k.lower()
            if any(n in kl for n in names):
                return k
        return None
    cu = col('uri')
    cn = col('track name', 'track-name', 'titel', 'songname', 'track_name')
    ca = col('artist name', 'künstler', 'artist', 'interpret')
    cr = col('begründung', 'reason')
    cy = col('youtube')
    if not cu:
        cl = col('link', 'spotify')
        if not cl:
            sys.exit('Keine Spalte mit Track-URI oder Spotify-Link gefunden: ' + ', '.join(keys))
        cu = cl
    out, seen = [], set()
    for r in rows:
        v = (r.get(cu) or '').strip()
        m = re.search(r'track[:/]([A-Za-z0-9]{22})', v)
        if not m:
            continue
        tid = m.group(1)
        if tid in seen:
            continue
        seen.add(tid)
        out.append({'id': tid, 'name': (r.get(cn) or '').strip() if cn else '', 'artist': (r.get(ca) or '').strip().replace(';', ', ') if ca else '', 'reason': (r.get(cr) or '').strip() if cr else '', 'yt': (re.search(r'([A-Za-z0-9_-]{11})$', (r.get(cy) or '').strip()) or [None, ''])[1] if cy else ''})
    return out


def embed_track(tid):
    h = get('https://open.spotify.com/embed/track/' + tid)
    if not h:
        return {}
    m = re.search(rb'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', h, re.S)
    if not m:
        return {}
    try:
        e = json.loads(m.group(1))['props']['pageProps']['state']['data']['entity']
    except Exception:
        return {}
    out = {'name': e.get('name') or e.get('title') or '', 'artist': ', '.join(a.get('name', '') for a in (e.get('artists') or []))}
    pv = (e.get('audioPreview') or {}).get('url') or ''
    m2 = re.search(r'mp3-preview/([0-9a-f]+)', pv)
    out['preview'] = m2.group(1) if m2 else ''
    imgs = ((e.get('visualIdentity') or {}).get('image') or [])
    if imgs:
        out['cover'] = sorted(imgs, key=lambda x: -(x.get('maxWidth') or 0))[0].get('url')
    return out


def oembed_cover(tid):
    b = get('https://open.spotify.com/oembed?url=' + urllib.parse.quote('https://open.spotify.com/track/' + tid))
    if not b:
        return None
    try:
        return json.loads(b).get('thumbnail_url')
    except Exception:
        return None


def youtube_id(title, artist):
    q = urllib.parse.quote_plus(f'{artist.split(",")[0]} {title}')
    h = get('https://www.youtube.com/results?search_query=' + q + '&hl=de&gl=CH')
    if not h:
        return ''
    m = re.search(rb'"videoRenderer":\{"videoId":"([A-Za-z0-9_-]{11})"', h) or re.search(rb'"videoId":"([A-Za-z0-9_-]{11})"', h)
    return m.group(1).decode() if m else ''


def main():
    if len(sys.argv) > 2 and sys.argv[1] == '--test':
        for tid in sys.argv[2:]:
            i = embed_track(tid); print(tid, i, 'oembed:', oembed_cover(tid), 'yt:', youtube_id(clean(i.get('name', '')), i.get('artist', '')))
        return
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    from PIL import Image
    import numpy as np
    csvrows = read_csv(sys.argv[1])
    if len(csvrows) > MAXN:
        print(f'Hinweis: {len(csvrows)} Songs im CSV, gekürzt auf {MAXN}.')
        csvrows = csvrows[:MAXN]
    p = open(IDX, encoding='utf-8').read()
    m = re.search(r'const S=(\[.*?\]\]);', p)
    S = json.loads(m.group(1))
    old = {s[3]: s for s in S}
    ids = [r['id'] for r in csvrows]
    new_ids = [i for i in ids if i not in old]
    gone = [s for s in S if s[3] not in set(ids)]
    print(f'Playlist: {len(ids)} Songs · neu: {len(new_ids)} · entfernt: {len(gone)}')
    if len(ids) < 50:
        sys.exit('Weniger als 50 Songs im CSV – sieht nicht nach der ganzen Playlist aus. Abbruch.')

    # Sprites laden, freie Kacheln suchen
    nsheets = 0
    while os.path.exists(os.path.join(ROOT, f's{nsheets}.webp')):
        nsheets += 1
    sheets = {k: Image.open(os.path.join(ROOT, f's{k}.webp')).convert('RGB') for k in range(nsheets)}
    keep = [old[i] for i in ids if i in old]
    used = set(tuple(s[4]) for s in keep if s[4])
    def free_slot():
        for k in range(nsheets + 1):
            if k not in sheets:
                sheets[k] = Image.new('RGB', (T * G, T * G), (240, 240, 240))
            for r in range(G):
                for c in range(G):
                    if (k, c, r) not in used:
                        used.add((k, c, r))
                        return [k, c, r]
        raise RuntimeError('kein Platz')
    changed_sheets = set()

    entries = {}
    for n, tid in enumerate(new_ids, 1):
        row = next(r for r in csvrows if r['id'] == tid)
        info = embed_track(tid)
        name = row['name'] or info.get('name', '')
        artist = row['artist'] or info.get('artist', '')
        cover = info.get('cover') or oembed_cover(tid)
        slot, dark = None, 0.5
        if cover:
            b = get(cover)
            if b:
                im = Image.open(io.BytesIO(b)).convert('RGB').resize((T, T), Image.LANCZOS)
                slot = free_slot()
                sheets[slot[0]].paste(im, (slot[1] * T, slot[2] * T))
                changed_sheets.add(slot[0])
                a = np.asarray(im).astype(float) / 255
                lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
                dark = round(float(min(1, max(0, 1 - lum.mean()))), 3)
        yt = row.get('yt') or youtube_id(clean(name), artist)
        entries[tid] = [clean(name) or name, artist, None, tid, slot, dark, info.get('preview', ''), yt]
        print(f'  + {n}/{len(new_ids)} {clean(name)} – {artist}  (Cover {"ja" if slot else "NEIN"}, Hörprobe {"ja" if info.get("preview") else "nein"}, YouTube {"ja" if yt else "nein"})')
        time.sleep(0.4)

    # neue Liste in Playlist-Reihenfolge
    out = [old.get(i) or entries[i] for i in ids]
    ytm = {r['id']: r.get('yt') for r in csvrows if r.get('yt')}
    for s in out:
        if len(s) > 7 and not s[7] and ytm.get(s[3]):
            s[7] = ytm[s[3]]
    # Kapitel: neue Songs bekommen das Kapitel davor; Reihenfolge der Kapitel darf nicht rückwärts laufen
    chs = [s[2] for s in out]
    # längste nicht fallende Folge der bestehenden Kapitel behalten, Ausreisser anpassen
    idx = [k for k, c in enumerate(chs) if c is not None]
    best, prev_of = [], {}
    import bisect
    tails, tails_k = [], []
    for k in idx:
        c = chs[k]
        pos = bisect.bisect_right(tails, c)
        prev_of[k] = tails_k[pos - 1] if pos > 0 else None
        if pos == len(tails):
            tails.append(c); tails_k.append(k)
        else:
            tails[pos] = c; tails_k[pos] = k
    keepk = set()
    k = tails_k[-1] if tails_k else None
    while k is not None:
        keepk.add(k); k = prev_of[k]
    cur = 0
    moved = []
    for k, s in enumerate(out):
        if k in keepk:
            cur = s[2]
        else:
            if s[2] is not None and s[2] != cur:
                moved.append((s[0], s[2], cur))
            s[2] = cur
    if moved:
        print('Kapitel angepasst (wegen neuer Reihenfolge):', moved)

    # schreiben
    js = json.dumps(out, ensure_ascii=False, separators=(',', ':'))
    p = p[:m.start(1)] + js + p[m.end(1):]
    p = re.sub(r'(\d+) Songs', lambda mm: f'{len(out)} Songs' if mm.group(1) == str(len(S)) else mm.group(0), p)
    open(IDX, 'w', encoding='utf-8').write(p)
    for k in changed_sheets:
        sheets[k].save(os.path.join(ROOT, f's{k}.webp'), 'WEBP', quality=82, method=6)

    # Tabellen
    import openpyxl
    from openpyxl.styles import Font
    raw = {r['id']: r for r in csvrows}
    today = datetime.date.today()
    def table(path, title, head):
        wb = openpyxl.Workbook(); ws = wb.active; ws.title = 'Playlist'
        ws.append([title]); ws['A1'].font = Font(bold=True, size=13)
        ws.append(head)
        for c in ws[2]: c.font = Font(bold=True)
        for n, s in enumerate(out, 1):
            r = raw.get(s[3], {})
            ws.append([n, s[2] or None, r.get('name') or s[0], r.get('artist') or s[1], 'https://open.spotify.com/track/' + s[3], ('https://www.youtube.com/watch?v=' + s[7]) if len(s) > 7 and s[7] else ''])
        for col, w in zip('ABCDEF', (6, 9, 34, 30, 54, 44)):
            ws.column_dimensions[col].width = w
        ws.freeze_panes = 'A3'
        wb.save(path)
    xl = re.search(r'href="(LOVE_EVOLVE_Tabelle[^"]+\.xlsx)"', p)
    if xl:
        table(os.path.join(ROOT, xl.group(1)), f'LOVE & EVOLVE · {len(out)} Songs · Stand: {today:%d.%m.%Y}', ['Pos', 'Kapitel', 'Song', 'Interpret', 'Spotify', 'YouTube'])
    en = os.path.join(ROOT, 'tools', 'en', 'LOVE_EVOLVE_Playlist.xlsx')
    if os.path.exists(os.path.dirname(en)):
        table(en, f'LOVE & EVOLVE · {len(out)} songs · as of {today:%-d %b %Y}', ['#', 'Chapter', 'Song', 'Artist', 'Spotify', 'YouTube'])

    summary = f'{len(out)} Songs, {len(new_ids)} neu, {len(gone)} entfernt'
    if new_ids:
        summary += '\nNeu: ' + '; '.join(f'{entries[i][0]} – {entries[i][1]} (Kapitel {next(s[2] for s in out if s[3]==i)})' + (f' – {raw[i]["reason"]}' if raw.get(i, {}).get('reason') else '') for i in new_ids)
    if gone:
        summary += '\nEntfernt: ' + '; '.join(f'{s[0]} – {s[1]}' for s in gone)
    print(summary)
    gh = os.environ.get('GITHUB_STEP_SUMMARY')
    if gh:
        open(gh, 'a').write('### Playlist-Abgleich\n\n' + summary.replace('\n', '\n\n') + '\n')
    open(os.path.join(ROOT, 'tools', 'last_sync.txt'), 'w').write(f'{datetime.datetime.now():%Y-%m-%d %H:%M}\n{summary}\n')


if __name__ == '__main__':
    main()
