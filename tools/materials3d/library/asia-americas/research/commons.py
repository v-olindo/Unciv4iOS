"""Finds reference photographs on Wikimedia Commons and measures colours in them. The photographs themselves are not committed.

    commons.py search "Angkor laterite wall" [count]          titles, sizes, licences
    commons.py article "Hanok" [count]                        photographs used in an article of the English Wikipedia
    commons.py category "Laterite walls" [count]              files and sub-categories of a Commons category
    commons.py text "Hanok" [pattern]                         the article as plain text, or only paragraphs that match
    commons.py get "File:Name.jpg" folder [width]             saves a copy for looking at, and its author and licence beside it as .json
    commons.py measure copy.jpg x0 y0 x1 y1 [x0 y0 x1 y1 ..]  median, 10th and 90th percentile of rectangles, given as fractions 0..1 from the top left

A photograph gives the hue and the spread of tones. It does not give the albedo: exposure and white balance are unknown. `measure` prints the
linear colour and its ratios to green for that reason; the lightness has to be anchored to something of known albedo in the same light
(limewash about 0.75, grey card 0.18, asphalt 0.04 fresh to 0.12 old) or to published ranges.
"""
import fcntl, hashlib, html, json, os, re, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php?"
AGENT = {"User-Agent": "GenericResearchClient/1.0"}


CACHE = os.environ.get("COMMONS_CACHE", os.path.join(tempfile.gettempdir(), "commons-cache"))
SPACING = 1.2     # seconds between requests of everybody who shares the cache folder: Wikimedia limits by address


def fetch(url):
    """Goes through one queue for all processes, and asks for nothing twice"""
    os.makedirs(CACHE, exist_ok=True)
    kept = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest())
    if os.path.exists(kept): return open(kept, "rb").read()
    for attempt in range(6):
        with open(os.path.join(CACHE, "lock"), "a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            time.sleep(max(0.0, min(SPACING, SPACING - time.time() + os.path.getmtime(lock.name))))
            os.utime(lock.name)
        wait = 3 * (attempt + 1)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as r: body = r.read()
            if b"too-busy" not in body[:300]:
                with open(kept + f".{os.getpid()}", "wb") as f: f.write(body)
                os.replace(kept + f".{os.getpid()}", kept)
                return body
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503): raise
            if (e.headers.get("Retry-After") or "").isdigit(): wait = max(wait, min(20, int(e.headers["Retry-After"])))
        time.sleep(wait)
    sys.exit("Wikimedia is too busy; try again in a minute, or use `article`, which does not need its search")


def ask(api=API, **query): return json.loads(fetch(api + urllib.parse.urlencode(dict(format="json", action="query", **query))))


def plain(field): return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", (field or {}).get("value", "")))).strip()


def describe(page):
    info = page["imageinfo"][0]
    meta = info.get("extmetadata", {})
    return {"title": page["title"], "page": info["descriptionurl"], "author": plain(meta.get("Artist"))[:120], "licence": plain(meta.get("LicenseShortName")),
            "licenceUrl": plain(meta.get("LicenseUrl")), "about": plain(meta.get("ImageDescription"))[:300], "size": [info["width"], info["height"]], "thumb": info.get("thumburl")}


INFO = dict(prop="imageinfo", iiprop="url|size|extmetadata")


def search(text, count=12):
    pages = ask(generator="search", gsrsearch=text + " filetype:bitmap", gsrnamespace=6, gsrlimit=count, **INFO).get("query", {}).get("pages", {})
    for p in sorted(pages.values(), key=lambda p: p["index"]):
        d = describe(p)
        print(f'{d["title"]} | {d["size"][0]}x{d["size"][1]} | {d["licence"]} | {d["author"][:40]} | {d["about"][:110]}')


WIKIPEDIA = "https://en.wikipedia.org/w/api.php?"


def article(title, count=40):
    pages = ask(WIKIPEDIA, generator="images", titles=title, redirects=1, gimlimit=count, **INFO).get("query", {}).get("pages", {})
    for p in pages.values():
        if "imageinfo" not in p or not p["title"].lower().endswith((".jpg", ".jpeg")): continue
        d = describe(p)
        print(f'{d["title"]} | {d["size"][0]}x{d["size"][1]} | {d["licence"]} | {d["author"][:40]} | {d["about"][:110]}')


def category(title, count=60):
    """No search needed, so it works when the search is too busy"""
    members = ask(list="categorymembers", cmtitle="Category:" + title, cmlimit=count, cmtype="file|subcat")["query"]["categorymembers"]
    for m in members: print(m["title"])


def text(title, pattern=None):
    page = next(iter(ask(WIKIPEDIA, prop="extracts", explaintext=1, titles=title, redirects=1)["query"]["pages"].values()))
    for line in page.get("extract", "No such article").split("\n"):
        if line.strip() and (not pattern or re.search(pattern, line, re.I)): print(line)


def get(title, folder, width=960):
    page = next(iter(ask(titles=title, iiurlwidth=width, **INFO)["query"]["pages"].values()))
    d = describe(page)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, re.sub(r"[^A-Za-z0-9]+", "_", title.split(":", 1)[-1].rsplit(".", 1)[0])[:60] + ".jpg")
    from PIL import Image
    import io
    Image.open(io.BytesIO(fetch(d.pop("thumb")))).convert("RGB").save(path, quality=92)
    json.dump(d, open(path[:-4] + ".json", "w"), indent=1, ensure_ascii=False)
    print(path, json.dumps(d, ensure_ascii=False))


def linear(c): return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def measure(path, boxes):
    import numpy as np
    from PIL import Image
    image = np.asarray(Image.open(path).convert("RGB"), float) / 255
    h, w = image.shape[:2]
    for i in range(0, len(boxes), 4):
        x0, y0, x1, y1 = boxes[i:i + 4]
        part = image[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].reshape(-1, 3)
        grey = part @ (0.2126, 0.7152, 0.0722)
        order = part[np.argsort(grey)]
        band = max(1, len(order) // 50)
        for name, q in (("p10", 0.1), ("median", 0.5), ("p90", 0.9)):
            at = int(q * (len(order) - 1))
            c = order[max(0, at - band):at + band + 1].mean(0)
            l = [linear(v) for v in c]
            print(f'{boxes[i:i + 4]} {name:6s} #{"".join(f"{int(v * 255 + .5):02x}" for v in c)} linear {l[0]:.3f} {l[1]:.3f} {l[2]:.3f} ratio {l[0] / max(l[1], 1e-4):.2f} 1 {l[2] / max(l[1], 1e-4):.2f}')


if __name__ == "__main__":
    command, *rest = sys.argv[1:]
    if command == "search": search(rest[0], int(rest[1]) if len(rest) > 1 else 12)
    elif command == "article": article(rest[0], int(rest[1]) if len(rest) > 1 else 40)
    elif command == "category": category(rest[0], int(rest[1]) if len(rest) > 1 else 60)
    elif command == "text": text(*rest[:2])
    elif command == "get": get(rest[0], rest[1], int(rest[2]) if len(rest) > 2 else 960)
    elif command == "measure": measure(rest[0], [float(v) for v in rest[1:]])
