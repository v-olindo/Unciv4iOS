"""
Pictures to model from, fetched once and never twice, one request at a time for everybody on this machine (Wikimedia throttles by address):
  python3 reference.py files "Category:Olympias (ship, 1987)" [more titles]     what is in a category or on a page of Commons: title, size, licence, author
  python3 reference.py search "trireme model"                                   files of Commons
  python3 reference.py page "Trireme" [wiki host]                               files used by an article, and its text into the cache
  python3 reference.py get <ship> "File:Olympias.1.JPG" [width]                 into <cache>/<ship>/, with its source in <cache>/<ship>/sources.json
  python3 reference.py met "trireme" | metget <ship> <object id>                 the Metropolitan Museum's open access (CC0)
The cache is $REFERENCES or ~/refs, outside the repository: pictures are looked at, not shipped. Widths are those Wikimedia keeps ready.
"""
import csv
import fcntl
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CACHE = os.environ.get('REFERENCES') or os.path.expanduser('~/refs')
AGENT = 'reference-fetcher/1.0 (one request at a time; caches)'
WIDTHS = (250, 330, 500, 960, 1280)
SPACING = {'commons.wikimedia.org': 5.0, 'en.wikipedia.org': 5.0, 'upload.wikimedia.org': 2.5}
COMMONS = 'https://commons.wikimedia.org/w/api.php?'
MET_CSV = 'https://media.githubusercontent.com/media/metmuseum/openaccess/master/MetObjects.csv'  # kept as a large file, of which raw.githubusercontent.com only has the pointer


def fetch(url, binary=False):
    """From the cache, or from the network in our turn"""
    os.makedirs(CACHE + '/raw', exist_ok=True)
    path = f'{CACHE}/raw/{hashlib.sha1(url.encode()).hexdigest()}'
    if not os.path.exists(path):
        host = urllib.parse.urlparse(url).hostname
        group = 'wikimedia pictures' if host.startswith('upload.') else 'wikimedia' if 'wiki' in host else host  # they count them apart
        busy = 0
        for attempt in range(60):
            with open(f'{CACHE}/{group}.lock', 'a+') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                if os.path.exists(path): break
                lock.seek(0)
                ready = float(lock.read().strip() or 0)
                time.sleep(max(0, ready - time.time()))
                wait, mine, data = SPACING.get(host, 0.5), 0, None
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': AGENT}), timeout=120) as answer: data = answer.read()
                    # Only searches are refused like that. Whoever asked for one waits, and lets the others go on meanwhile.
                    if not binary and b'too-busy' in data[:400]: busy, mine, data = busy + 1, 20 * (busy + 1), None
                except urllib.error.HTTPError as e:
                    if e.code not in (429, 500, 502, 503, 504): raise
                    wait = float(e.headers.get('Retry-After') or 20) + 1  # and that counts for everybody
                lock.seek(0); lock.truncate(); lock.write(str(time.time() + wait)); lock.flush()
                if data is not None:
                    with open(path + '.part', 'wb') as out: out.write(data)
                    os.replace(path + '.part', path)
                    break
            if busy > 6: sys.exit('Searches are refused at the moment, as their servers are busy. Ask for a category or a page instead: ' + url)
            print(f'{host} is busy, waiting {max(wait, mine):.0f} s', file=sys.stderr)
            time.sleep(mine)
        else: sys.exit('Gave up on ' + url)
    with open(path, 'rb') as file: return file.read() if binary else file.read().decode()


def ask(host='commons.wikimedia.org', **what):
    return json.loads(fetch(f'https://{host}/w/api.php?' + urllib.parse.urlencode({'format': 'json', 'formatversion': 2, **what})))


def plain(html): return re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', html or '')).strip()


def told(pages):
    for p in sorted(pages, key=lambda p: p['title']):
        for i in p.get('imageinfo', []):
            m = {k: plain(v.get('value')) if isinstance(v.get('value'), str) else v.get('value') for k, v in i.get('extmetadata', {}).items()}
            print(f"{p['title']} | {i['width']}x{i['height']} | {m.get('LicenseShortName', '?')} | {m.get('Artist', '?')[:50]} | {m.get('ImageDescription', '')[:140]}")


INFO = dict(prop='imageinfo', iiprop='url|size|extmetadata', iiextmetadatafilter='LicenseShortName|Artist|ImageDescription|LicenseUrl')


def files(title):
    if title.startswith('Category:'):
        sub = ask(action='query', list='categorymembers', cmtitle=title, cmtype='subcat', cmlimit=100).get('query', {}).get('categorymembers', [])
        if sub: print('Categories within:', '; '.join(s['title'] for s in sub))
        found = ask(action='query', generator='categorymembers', gcmtitle=title, gcmtype='file', gcmlimit=50, **INFO)
    else: found = ask(action='query', generator='images', titles=title, gimlimit=50, **INFO)
    told(found.get('query', {}).get('pages', []))


def noted(ship, name, **source):
    path = f'{CACHE}/{ship}/sources.json'
    known = json.load(open(path)) if os.path.exists(path) else {}
    known[name] = source
    json.dump(known, open(path, 'w'), indent=1)


def get(ship, title, width=960):
    title = title if title.startswith('File:') else 'File:' + title
    page = ask(action='query', titles=title, iiurlwidth=width, **INFO)['query']['pages'][0]
    i = page['imageinfo'][0]
    width = min((w for w in WIDTHS if w >= width), default=1280)
    url = i.get('thumburl') if i['width'] > width else i['url']
    name = re.sub(r'[^A-Za-z0-9._-]+', '_', title[5:])
    if url != i['url'] and not name.lower().endswith(('.jpg', '.jpeg', '.png')): name += '.png'
    os.makedirs(f'{CACHE}/{ship}', exist_ok=True)
    with open(f'{CACHE}/{ship}/{name}', 'wb') as out: out.write(fetch(url, True))
    m = {k: plain(str(v.get('value'))) for k, v in i.get('extmetadata', {}).items()}
    noted(ship, name, title=title, page='https://commons.wikimedia.org/wiki/' + urllib.parse.quote(title.replace(' ', '_')), author=m.get('Artist', '?'), licence=m.get('LicenseShortName', '?'), about=m.get('ImageDescription', '')[:300])
    print(f'{CACHE}/{ship}/{name}')


def met(words):
    path = CACHE + '/MetObjects.csv'
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        with urllib.request.urlopen(urllib.request.Request(MET_CSV, headers={'User-Agent': AGENT}), timeout=900) as answer, open(path + '.part', 'wb') as out:
            while chunk := answer.read(1 << 20): out.write(chunk)
        os.replace(path + '.part', path)
    csv.field_size_limit(1 << 24)
    wanted = [w.lower() for w in words.split()]
    with open(path, encoding='utf-8-sig', newline='') as file:
        for row in csv.DictReader(file):
            if row['Is Public Domain'] != 'True': continue
            text = ' '.join(row[k] for k in ('Title', 'Object Name', 'Tags', 'Classification', 'Medium')).lower()
            if all(re.search(r'\b' + re.escape(w), text) for w in wanted): print(row['Object ID'], '|', row['Title'][:80], '|', row['Object Name'], '|', row['Culture'], '|', row['Object Date'], '|', row['Medium'][:60])


def metget(ship, number):
    o = json.loads(fetch(f'https://collectionapi.metmuseum.org/public/collection/v1/objects/{number}'))
    os.makedirs(f'{CACHE}/{ship}', exist_ok=True)
    for k, url in enumerate([o.get('primaryImageSmall') or o.get('primaryImage'), *[u.replace('/original/', '/web-large/') for u in o.get('additionalImages', [])]][:8]):
        if not url: continue
        name = f'met-{number}-{k}.jpg'
        with open(f'{CACHE}/{ship}/{name}', 'wb') as out: out.write(fetch(urllib.parse.quote(url, safe=':/%'), True))
        noted(ship, name, title=o['title'], page=o['objectURL'], author='The Metropolitan Museum of Art', licence='CC0', about=f"{o['culture']} {o['objectDate']} {o['medium']} {o['dimensions']}"[:300])
        print(f'{CACHE}/{ship}/{name}')


def page(title, host='en.wikipedia.org'):
    text = ask(host, action='query', prop='extracts', explaintext=1, titles=title)['query']['pages'][0].get('extract', '')
    os.makedirs(CACHE + '/text', exist_ok=True)
    out = f"{CACHE}/text/{re.sub(r'[^A-Za-z0-9]+', '_', title)}.txt"
    with open(out, 'w') as file: file.write(text)
    print('Text:', out, len(text))
    for p in ask(host, action='query', generator='images', titles=title, gimlimit=50, prop='imageinfo', iiprop='size').get('query', {}).get('pages', []): print(p['title'])


if __name__ == '__main__':
    do, rest = sys.argv[1], sys.argv[2:]
    if do == 'files': [files(t) for t in rest]
    elif do == 'search': told(ask(action='query', generator='search', gsrsearch=' '.join(rest), gsrnamespace=6, gsrlimit=30, **INFO).get('query', {}).get('pages', []))
    elif do == 'page': page(*rest)
    elif do == 'get': get(rest[0], rest[1], int(rest[2]) if len(rest) > 2 else 960)
    elif do == 'met': met(' '.join(rest))
    elif do == 'metget': metget(*rest)
    else: sys.exit(__doc__)
