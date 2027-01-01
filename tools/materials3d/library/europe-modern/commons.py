"""Finds reference photographs on Wikimedia Commons and measures colours in them. Photographs stay in a cache outside the repository.

  commons.py search "granite setts street" [count]     lists files, and makes a numbered contact sheet to look at
  commons.py category "Sett paving" [count] [skip]     the same for a category, and names its subcategories. Prefer this: Commons' search is often
                                                       too busy to answer, categories always work
  commons.py get "File:Name.jpg"                       one picture, 960 wide, with licence and author
  commons.py measure "File:Name.jpg" x0 y0 x1 y1 [gx0 gy0 gx1 gy1]
        colour of a part (fractions 0..1 of width and height, from the top left): median, 10% and 90% in linear light, and sRGB hex. The second part,
        if given, is something in the same light that is known to be neutral grey or white: removes the light's tint, not its brightness.

Any number of these may run at once: locks keep all of them together at about one request a second, and everybody waits as long as the site asks for.
Categories and files are read from the site's pages. Only `search` needs the API, which allows a few calls a minute.
"""
import fcntl, html, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw

CACHE = os.environ.get("COMMONS_CACHE", "/tmp/commons-cache")
AGENT = "material-reference-lookup/1.0 (non-commercial; python-urllib)"
API = "https://commons.wikimedia.org/w/api.php?"
os.makedirs(CACHE, exist_ok=True)


def fetch(url):
    kind = "api" if "api.php" in url else "images" if "upload." in url or "thumb." in url else "pages"
    for attempt in range(14):
        with open(os.path.join(CACHE, "gate-" + kind), "a+") as lock:      # one at a time, over all processes; whoever is told to wait does so outside
            fcntl.flock(lock, fcntl.LOCK_EX)
            time.sleep(2.0 if kind == "api" else 0.7)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=20) as r: return r.read()
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503, 504): raise
                wait = int(e.headers.get("Retry-After") or 0) or 2 + attempt
            except (urllib.error.URLError, TimeoutError): wait = 3
        time.sleep(min(60, wait) + 0.5)
    raise SystemExit("Commons keeps refusing: " + url)


def page(title):
    """A page of the site, kept"""
    name = os.path.join(CACHE, "h" + str(hash_(title)) + ".html")
    if not os.path.exists(name):
        try: data = fetch("https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe=":/(),'"))
        except urllib.error.HTTPError as e:
            if e.code == 404: return ""
            raise
        with open(name, "wb") as f: f.write(data)
    return open(name, encoding="utf-8").read()


def links(text, space):
    return list(dict.fromkeys(html.unescape(urllib.parse.unquote(m)).replace("_", " ") for m in re.findall('href="/wiki/' + space + ':([^"#?]+)"', text)))


def file_info(title):
    """What the page of a file says about it"""
    text = html.unescape(page(title))
    if 'class="fullImageLink"' not in text: return
    def words(part): return " ".join(re.sub("<style.*?</style>|<[^>]+>", " ", part, flags=re.S).split())
    def cell(name):
        at = text.find('id="fileinfotpl_' + name)
        return words(re.split("</td>", text[at:at + 6000])[1]) if at > 0 else ""
    link = text[text.index('class="fullImageLink"'):][:6000]
    images = [u.split("?")[0] for u in re.findall(r'(?:src|href)="(https://[^"]+)"', link)]
    full = next(u for u in images if "upload." in u)
    # Originals are refused after a few; the largest small version will do, also for pictures narrower than 960
    sizes = {int(m.group(1)): u.split("?")[0] for u in re.findall(r'(?:src|href)="(https://[^"]+)"', text) for m in [re.search(r"/(\d+)px-[^/]*$", u.split("?")[0])] if m and full.rsplit("/", 1)[1] in u}
    thumb = sizes[max(k for k in sizes if k <= 1280)] if any(k <= 1280 for k in sizes) else full
    # Of the file, not of the site: <link rel="license"> and the foot of every page name the licence of Commons' own texts
    content = text[text.index('id="mw-content-text"'):]
    if 'id="catlinks"' in content: content = content[:content.index('id="catlinks"')]
    found = []
    for kind, version in re.findall(r"creativecommons\.org/licenses/([a-z-]+)/([0-9.]+)", content): found.append("CC " + kind.upper() + " " + version)
    if "creativecommons.org/publicdomain/zero" in content: found.append("CC0")
    if "creativecommons.org/publicdomain/mark" in content or re.search(r"(in|into) the public domain|>\s*Public domain\s*<", content): found.append("public domain")
    if re.search("GNU Free Documentation License", content): found.append("GFDL")
    licence = " / ".join(dict.fromkeys(found)) or "not recognised: read the page"
    author = cell("aut")
    return dict(title=title, page="https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe=":/(),'"), thumb=thumb,
                mime="image/png" if full.lower().endswith("png") else "image/jpeg", licence=licence, author=author[:80], about=cell("desc")[:160])


def info(titles=None, **query):
    if titles: return [i for i in map(file_info, titles.split("|")) if i]
    url = API + urllib.parse.urlencode(dict(action="query", format="json", prop="imageinfo", iiprop="url|extmetadata|mime", iiurlwidth=960, **query))
    name = os.path.join(CACHE, "q" + str(abs(hash_(url))) + ".json")
    if not os.path.exists(name):
        for attempt in range(4):
            data = fetch(url)
            error = json.loads(data).get("error")
            if not error: break
            print("Commons says:", error["code"], file=sys.stderr)
            time.sleep(4)
        else: raise SystemExit("Commons did not answer; nothing was found out. For searches, try `category` instead")
        with open(name, "wb") as f: f.write(data)
    pages = json.load(open(name)).get("query", {}).get("pages", {}).values()
    result = []
    for p in sorted(pages, key=lambda p: p.get("index", 0)):
        if "imageinfo" not in p: continue
        i, meta = p["imageinfo"][0], p["imageinfo"][0].get("extmetadata", {})
        def text(k): return " ".join(html.unescape(re.sub("<[^>]+>", " ", str(meta.get(k, {}).get("value", "")))).split())
        result.append(dict(title=p["title"], page=i.get("descriptionurl"), thumb=i.get("thumburl") or i["url"], mime=i.get("mime"), licence=text("LicenseShortName"), author=text("Artist")[:80], about=text("ImageDescription")[:160]))
    return result


def hash_(s):
    import zlib
    return zlib.crc32(s.encode())


def picture(i):
    name = os.path.join(CACHE, "p" + str(hash_(i["thumb"])) + ".jpg")
    if not os.path.exists(name): Image.open(io.BytesIO(fetch(i["thumb"]))).convert("RGB").save(name, quality=94)
    return name


def line(i): return f"{i['title']}\n    {i['page']}\n    {i['licence']} | {i['author']} | {i['about']}"


def linear(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def srgb(a): return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 0) ** (1 / 2.4) - 0.055)
def hex_(a): return "#" + "".join("%02x" % int(round(float(np.clip(c, 0, 1)) * 255)) for c in srgb(np.array(a)))


def measure(path, box, grey=None):
    a = linear(np.asarray(Image.open(path).convert("RGB"), float) / 255)
    h, w, _ = a.shape
    def part(b): return a[int(b[1] * h):max(int(b[3] * h), int(b[1] * h) + 1), int(b[0] * w):max(int(b[2] * w), int(b[0] * w) + 1)].reshape(-1, 3)
    p = part(box)
    if grey:
        g = np.median(part(grey), 0)
        p = p * (g.mean() / g)
    order = p[np.argsort(p @ [0.2126, 0.7152, 0.0722])]
    n = len(order)
    return dict(median=np.median(p, 0), dark=order[:max(1, n // 5)].mean(0), light=order[-max(1, n // 5):].mean(0))


def main():
    command, rest = sys.argv[1], sys.argv[2:]
    if command in ("search", "category"):
        count = int(rest[1]) if len(rest) > 1 else 8
        if command == "category":
            title = "Category:" + rest[0].removeprefix("Category:")
            text = page(title)
            if not text: raise SystemExit("There is no category of that name. Try the singular or plural, or find the name on the page of a wider one")
            if "mw-subcategories" in text:
                part = text[text.index('id="mw-subcategories"'):]
                ends = [part.find(x) for x in ('id="mw-pages"', 'id="mw-category-media"', 'id="catlinks"') if part.find(x) > 0]
                print("subcategories:", "; ".join(links(part[:min(ends)], "Category")))
            print("is in:", "; ".join(links(text[text.index('id="catlinks"'):], "Category")[:12]) if 'id="catlinks"' in text else "")
            files = [f for f in links(text[text.index('id="mw-category-media"'):], "File") if f.lower().endswith((".jpg", ".jpeg", ".png"))] if 'id="mw-category-media"' in text else []
            skip = int(rest[2]) if len(rest) > 2 else 0
            small = {}      # the small pictures on the category's page are enough to choose from; licence and author come with `get`
            for box in re.findall(r'<li class="gallerybox".*?</li>', text, flags=re.S):
                name, source = re.search('href="/wiki/File:([^"#?]+)"', box), re.search(r'https://[^" ]+/250px-[^" ?]+', box) or re.search(r'src="(https://[^"?]+)', box)
                if name and source: small[html.unescape(urllib.parse.unquote(name.group(1))).replace("_", " ")] = html.unescape(source.group(source.lastindex or 0))
            print(len(files), "pictures in it (first page)")
            files = files[skip:skip + count]
            found = [dict(title="File:" + f, thumb=small[f], mime="image/jpeg") for f in files if f in small]
        else: found = info(generator="search", gsrsearch=rest[0] + " filetype:bitmap", gsrnamespace=6, gsrlimit=count)
        found = [i for i in found if i["mime"] in ("image/jpeg", "image/png")]
        columns, size = 4, 380
        sheet = Image.new("RGB", (columns * size, max(1, -(-len(found) // columns)) * size), "white")
        for n, i in enumerate(found):
            print(n + 1, line(i) if "page" in i else i["title"])
            im = Image.open(picture(i))
            im = im.resize([max(1, round(k * (size - 6) / max(im.size))) for k in im.size])
            at = (n % columns * size, n // columns * size)
            sheet.paste(im, at)
            ImageDraw.Draw(sheet).text((at[0] + 5, at[1] + 5), str(n + 1), fill="yellow", stroke_fill="black", stroke_width=2)
        if not found: return print("no pictures here")
        name = os.path.join(CACHE, "sheet" + str(hash_(" ".join(rest))) + ".jpg")
        sheet.save(name, quality=88)
        print("LOOK AT", name)
        return
    i = info(titles=rest[0])
    if not i: raise SystemExit("no such file")
    path = picture(i[0])
    if command == "get": print(line(i[0]), "\nLOOK AT", path)
    if command == "measure":
        v = [float(x) for x in rest[1:]]
        for k, c in measure(path, v[:4], v[4:8] or None).items(): print(f"{k:7} linear {c[0]:.3f} {c[1]:.3f} {c[2]:.3f}  {hex_(c)}")


if __name__ == "__main__": main()
