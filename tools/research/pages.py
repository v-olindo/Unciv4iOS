"""Reference pictures by way of the ordinary pages of Wikipedia and Commons. Their caches serve those while the API answers 429, and since 2026 they link their thumbnails on
thumb.wikimedia.org, which allows far more than upload.wikimedia.org. Goes through the one queue and the cache of pictures.py beside it, with its manners.
  pages.py page "Pike square" [lang]           pictures of an article with their captions
  pages.py cat "Landsknecht" [filter-regex]    files and sub-categories of a category of Commons (200 a page)
  pages.py text "Pike square" [regex]          paragraphs of the article
  pages.py get "File:Name.jpg" folder [width]  copy (250 330 500 960 1280), licence and author beside it as .json
  pages.py sheet folder out.jpg [columns]      contact sheet of a folder with numbers and names
"""
import sys, os, re, html, json, hashlib, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pictures as P
strip = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<style.*?</style>|<[^>]+>', ' ', s, flags=re.S))).strip()
def q(t): return urllib.parse.quote(t.replace(' ', '_'), safe="/:(),!'")
def body(url): return P.fetch(url).decode('utf8', 'replace')
def files(h):
    seen = {}
    for m in re.finditer(r'href="[^"]*?(?:File|Datei|Fichier|Archivo):([^"#?]+)"', h):
        n = urllib.parse.unquote(m.group(1)).replace('_', ' ')
        if not re.search(r'\.(jpe?g|png|tiff?)$', n, re.I): continue
        t = h[m.end():m.end() + 2500]
        c = re.search(r'<figcaption>(.*?)</figcaption>|<div class="gallerytext">(.*?)</div>', t, re.S)
        cap = strip((c.group(1) or c.group(2) or '')) if c else ''
        if n not in seen or len(cap) > len(seen[n]): seen[n] = cap
    return seen
def page(t, lang='en'):
    for n, c in files(body(f'https://{lang}.wikipedia.org/wiki/{q(t)}')).items(): print(f'File:{n} | {c[:200]}')
def cat(t, rx='.'):
    h = body(f'https://commons.wikimedia.org/wiki/Category:{q(t)}')
    for m in dict.fromkeys(re.findall(r'href="/wiki/Category:([^"]+)" title="Category:[^"]*">', h)): print('SUB', urllib.parse.unquote(m))
    for n in files(h):
        if re.search(rx, n, re.I): print('File:' + n)
def text(t, rx='.'):
    h = body(f'https://en.wikipedia.org/wiki/{q(t)}')
    for m in re.finditer(r'<(p|li|h2|h3)[^>]*>(.*?)</\1>', h, re.S):
        s = strip(m.group(2))
        if len(s) > 30 and re.search(rx, s, re.I): print('-', s)
def get(f, folder, width=960):
    n = f.split(':', 1)[1].replace(' ', '_'); d = hashlib.md5(n.encode()).hexdigest(); e = urllib.parse.quote(n, safe="(),!'")
    h = body('https://commons.wikimedia.org/wiki/File:' + e).replace('&#95;', '_')
    lic = re.search(r'licensetpl_short"[^>]*>(.*?)<', h); au = re.search(r'id="fileinfotpl_aut"[^>]*>.*?</td>\s*<td>(.*?)</td>', h, re.S); ds = re.search(r'id="fileinfotpl_desc"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>', h, re.S)
    about = {'source': 'File:' + n, 'page': 'https://commons.wikimedia.org/wiki/File:' + e, 'licence': strip(lic.group(1)) if lic else '?', 'author': strip(au.group(1))[:120] if au else '', 'about': strip(ds.group(1))[:400] if ds else ''}
    if not (P.FREE.match(about['licence']) or 'CeCILL' in about['licence']): print('NOT FETCHED, licence', about['licence'], f); return
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, re.sub(r'[^A-Za-z0-9]+', '_', n.rsplit('.', 1)[0])[:60])
    size = re.search(r'([\d,]+) × ([\d,]+) pixels', h); wide = int(size.group(1).replace(',', '')) if size else 99999
    base = f'https://upload.wikimedia.org/wikipedia/commons/'
    url = base + f'{d[0]}/{d[:2]}/{e}' if wide <= width else 'https://thumb.wikimedia.org/wikipedia/commons/' + f'thumb/{d[0]}/{d[:2]}/{e}/{width}px-{e}' + ('.jpg' if n.lower().endswith(('tif', 'tiff')) else '')
    m = re.search(r'https://thumb\.wikimedia\.org/[^"?]*?/%dpx-[^"?]*' % width, h)
    if m: url = m.group(0)
    elif wide <= width:
        m = re.findall(r'https://thumb\.wikimedia\.org/wikipedia/commons/thumb/%s/%s/[^"?]*?/(\d+)px-[^"?]*' % (d[0], d[:2]), h)
        if m: url = f'https://thumb.wikimedia.org/wikipedia/commons/thumb/{d[0]}/{d[:2]}/{e}/{max(map(int, m))}px-{e}'
    raw = P.fetch(url)
    from PIL import Image
    import io
    im = Image.open(io.BytesIO(raw)).convert('RGB'); im.thumbnail((1400, 1400)); im.save(out + '.jpg', quality=90)
    json.dump(about, open(out + '.json', 'w'), indent=1, ensure_ascii=False)
    print(out + '.jpg', im.size, about['licence'], '|', about['author'], '|', about['about'][:160])
def sheet(folder, out, columns=5, cell=360):
    from PIL import Image, ImageDraw
    fs = sorted(x for x in os.listdir(folder) if x.endswith('.jpg'))
    rows = -(-len(fs) // int(columns)); S = Image.new('RGB', (int(columns) * cell, rows * (cell + 16)), 'white'); dr = ImageDraw.Draw(S)
    for i, x in enumerate(fs):
        im = Image.open(os.path.join(folder, x)); im.thumbnail((cell, cell)); S.paste(im, (i % int(columns) * cell, i // int(columns) * (cell + 16))); dr.text((i % int(columns) * cell + 2, i // int(columns) * (cell + 16) + cell + 2), f'{i} {x[:52]}', fill='black')
    S.save(out, quality=88); print(out, S.size, len(fs))
a = sys.argv
if __name__ == '__main__': {'page': page, 'cat': cat, 'text': text, 'get': lambda f, d, w=960: get(f, d, int(w)), 'sheet': sheet}[a[1]](*a[2:])
