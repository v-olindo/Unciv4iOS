"""The one way to fetch reference pictures, for all sessions: Wikimedia Commons, texts of Wikipedia, and the Metropolitan Museum's open collection.

    pictures.py search "Angkor laterite wall" [count]          Commons: titles, sizes, licences
    pictures.py category "Laterite walls" [count]              Commons: files and sub-categories. Lighter on them than searching
    pictures.py article "Hanok" [count]                        photographs used in an article of the English Wikipedia
    pictures.py text "Hanok" [pattern]                         the article as plain text, or only paragraphs that match
    pictures.py met "bronze helmet" [count] [culture=Greek]    the Met's objects without copyright, from its list; nothing is asked of its server
    pictures.py get "File:Name.jpg" folder [width]             a copy for looking at, author and licence beside it as .json
    pictures.py get met:247993 folder                          the same for an object of the Met
    pictures.py measure copy.jpg x0 y0 x1 y1 [x0 y0 x1 y1 ..]  colours of rectangles, given as fractions 0..1 from the top left
    pictures.py find "roman tile" [count]                      what is known already, on the branch, on this machine and in index.jsonl: asks nobody, so START HERE
    pictures.py know list.txt                                  notes author, licence and address of Commons files, one title a line, 50 to a request, in index.jsonl beside this file
    pictures.py share                                          adds this machine's pictures to a local branch claude/reference-library, and says how to push it

Manners, and please keep to them:
  - One request at a time for everybody on a machine, 1.5 seconds apart. All cloud sessions share their addresses, so do not run several fetchers side by side elsewhere either.
  - Told to wait (429, 503), it waits as long as it is told, then twice as long each time, and gives up after the fifth. Do not work around that.
  - Commons serves thumbnails in fixed widths only (WIDTHS); others are refused. 960 is enough to measure colours.
  - Nothing is fetched twice. Before the network it looks into the library: the branch claude/reference-library, if there is one, and what this machine has.
    For what is only in index.jsonl it need not ask Commons what the file is: one request instead of two.
  - The Met: its list and its entries answer. Its pictures (images.metmuseum.org) sent on to images2.metmuseum.org on 1 January 2027, which was not allowed from the cloud.
  - Wikimedia asks programs to say who runs them. The name here says nothing about that, as nobody has allowed it to. If the owner does, set RESEARCH_AGENT.

Pictures are for looking and measuring. They are not for the repository's other branches, nor for the game. Only free licences are fetched, and the licence goes along.

What a photograph tells: the hue and the spread of tones, not how bright a thing is, as exposure and white balance are unknown. So `measure` prints ratios to green as well; brightness
has to come from something known in the same light (limewash about 0.75, grey card 0.18, asphalt 0.04 fresh to 0.12 old) or from published values.
"""
import csv
import fcntl
import gzip
import hashlib
import html
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

API, WIKIPEDIA = "https://commons.wikimedia.org/w/api.php?", "https://en.wikipedia.org/w/api.php?"
MET, MET_LIST = "https://collectionapi.metmuseum.org/public/collection/v1/objects/", "https://media.githubusercontent.com/media/metmuseum/openaccess/master/MetObjects.csv"
AGENT = {"User-Agent": os.environ.get("RESEARCH_AGENT", "GenericResearchClient/1.0")}
CACHE = os.environ.get("RESEARCH_CACHE", os.path.join(tempfile.gettempdir(), "research-cache"))
BRANCH = "claude/reference-library"                 # index.jsonl, and pictures/<sha1 of the source>.jpg
LIBRARY = "origin/" + BRANCH
HERE = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(HERE, "index.jsonl")           # no pictures: what they are, and where
WIDTHS = 20, 40, 60, 120, 250, 330, 500, 960, 1280, 1920, 3840
SPACING, TRIES = 1.5, 5
FREE = re.compile(r"^(cc0|cc[ -]by|public domain|pd|no restrictions|fal|attribution|gfdl|mit|ogl)", re.I)


def refused(about):
    """Why a picture may not go into the library, or None: what has an author's licence needs the author's name beside it"""
    if not FREE.match(about["licence"]): return f"licence is '{about['licence']}', not known to be free"
    if not about["author"].strip() and not re.match(r"(cc0|public domain|pd|no restrictions)", about["licence"], re.I): return "nobody is named as its author"


# --- asking ---

def fetch(url, keep=True):
    """Through one queue for all processes of this machine, and nothing twice"""
    os.makedirs(CACHE, exist_ok=True)
    kept = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest())
    if keep and os.path.exists(kept):
        with open(kept, "rb") as f: return f.read()
    wait = 5.0
    for attempt in range(TRIES):
        with open(os.path.join(CACHE, "lock"), "a+") as lock:
            # Held while it is asked as well, so that there is never more than one request under way
            fcntl.flock(lock, fcntl.LOCK_EX)
            time.sleep(max(0.0, min(SPACING, SPACING - time.time() + os.path.getmtime(lock.name))))
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r: body = r.read()
                if b"too-busy" not in body[:300]:
                    if keep:
                        with open(kept + f".{os.getpid()}", "wb") as f: f.write(body)
                        os.replace(kept + f".{os.getpid()}", kept)
                    return body
            except urllib.error.HTTPError as e:
                if e.code not in (429, 500, 502, 503): raise
                told = e.headers.get("Retry-After") or ""
                if told.isdigit():
                    if int(told) > 300: sys.exit(f"{urllib.parse.urlsplit(url).netloc} asks to wait {told} seconds. Come back later.")
                    wait = max(wait, float(told))
            except urllib.error.URLError as e: sys.exit(f"{url}: {e.reason}. If a host is named as not allowed: a person has to allow it, see the proxy's message.")
            finally: os.utime(lock.name)
        if attempt + 1 < TRIES: time.sleep(wait)
        wait *= 2
    sys.exit(f"{urllib.parse.urlsplit(url).netloc} is too busy. Come back later, or use what the library has.")


def ask(api=API, **query): return json.loads(fetch(api + urllib.parse.urlencode(dict(format="json", action="query", **query))))


# --- the library ---

def git(*args, **more): return subprocess.run(["git", "-C", HERE, *args], capture_output=True, **more)


def entries(lines, on): return {e["source"]: {**e, "on": on} for e in map(json.loads, lines)}


def library():
    """What is there: source -> entry. In index.jsonl, on this machine, on the branch: the later ones have the picture as well, and come first"""
    out = {}
    if os.path.exists(INDEX):
        with open(INDEX, encoding="utf-8") as f: out.update(entries(f, "index"))
    path = os.path.join(CACHE, "index.jsonl")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f: out.update(entries(f, "machine"))
    if git("fetch", "-q", "origin", f"+refs/heads/{BRANCH}:refs/remotes/{LIBRARY}").returncode == 0:
        out.update(entries(git("show", LIBRARY + ":index.jsonl").stdout.decode("utf-8").splitlines(), "branch"))
    return out


def share():
    """A commit with the library as it is on the branch and what this machine has beyond it. Made beside the working tree, which stays as it is"""
    have = library()
    mine = {k: e for k, e in have.items() if e["on"] == "machine"}
    if not mine: return print("This machine has nothing that the branch has not")
    base = git("rev-parse", "-q", "--verify", LIBRARY).stdout.decode().strip()
    place = dict(os.environ, GIT_INDEX_FILE=os.path.join(CACHE, f"git-index.{os.getpid()}"))
    def need(*args, **more):
        done = git(*args, env=place, **more)
        if done.returncode: sys.exit(done.stderr.decode())
        return done.stdout.decode().strip()
    try:
        need("read-tree", base or "--empty")
        rows = []
        for source in mine:
            number = hashlib.sha1(source.encode()).hexdigest()
            rows.append(f'100644 {need("hash-object", "-w", os.path.join(CACHE, "pictures", number + ".jpg"))}\tpictures/{number}.jpg')
        known = [{k: v for k, v in e.items() if k != "on"} for _, e in sorted(have.items()) if e["on"] != "index"]
        text = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in known)
        rows.append(f'100644 {need("hash-object", "-w", "--stdin", input=text.encode())}\tindex.jsonl')
        need("update-index", "--add", "--index-info", input="\n".join(rows).encode() + b"\n")
        commit = need("commit-tree", need("write-tree"), *(["-p", base] if base else []), "-m", f"{len(mine)} reference pictures more, {len(known)} in all")
        need("update-ref", "refs/heads/" + BRANCH, commit)
    finally:
        if os.path.exists(place["GIT_INDEX_FILE"]): os.remove(place["GIT_INDEX_FILE"])
    print(f"{len(mine)} pictures added to the local branch {BRANCH}, {len(known)} in all. Who may push to it: git push origin {BRANCH}\nIf that is refused because somebody was faster: run share again, then push again.")


def find(words, count=30):
    words = words.lower().split()
    for source, e in library().items():
        if all(w in " ".join((e["title"], e["about"], e["author"])).lower() for w in words):
            print(f'{e["on"]} | {source} | {e["licence"]} | {e["author"][:40]} | {e["about"][:110]}')
            count -= 1
            if not count: return


def know(path):
    """What Commons says of these files, without the pictures"""
    with open(path, encoding="utf-8") as f: titles = list(dict.fromkeys(line.strip().replace("_", " ") for line in f if line.strip()))
    have = library()
    titles = [t for t in titles if t not in have]
    count = 0
    for i in range(0, len(titles), 50):
        found = {}
        for page in ask(titles="|".join(titles[i:i + 50]), iiurlwidth=960, **INFO)["query"]["pages"].values():
            if "imageinfo" not in page: print("not there:", page["title"]); continue
            e = describe(page)
            if refused(e): print(f'{page["title"]}: {refused(e)}'); continue
            found[page["title"]] = {"source": page["title"], **e}
        # At once, as they may ask us to come back later for the rest
        with open(INDEX, "a", encoding="utf-8") as f:
            for _, e in sorted(found.items()): f.write(json.dumps(e, ensure_ascii=False) + "\n")
        count += len(found)
        print(count, "more in", INDEX, flush=True)


def picture(source, describe, url_of):
    """@return the picture as bytes and what is known about it: from the library, else from the network, which then is noted in index.jsonl in the cache"""
    number = hashlib.sha1(source.encode()).hexdigest()
    have = library().get(source)
    if have and have["on"] != "index":
        if have["on"] == "branch": return git("show", f"{LIBRARY}:pictures/{number}.jpg").stdout, have
        with open(os.path.join(CACHE, "pictures", number + ".jpg"), "rb") as f: return f.read(), have
    about = have or describe()
    if refused(about): sys.exit(f"{source}: {refused(about)}. Not fetched.")
    from PIL import Image
    out = io.BytesIO()
    image = Image.open(io.BytesIO(fetch(url_of(about)))).convert("RGB")
    image.thumbnail((1280, 1280))
    image.save(out, "JPEG", quality=90)
    os.makedirs(os.path.join(CACHE, "pictures"), exist_ok=True)
    with open(os.path.join(CACHE, "pictures", number + ".jpg"), "wb") as f: f.write(out.getvalue())
    entry = {"source": source, **{k: v for k, v in about.items() if k not in ("thumb", "on", "source")}, "sha256": hashlib.sha256(out.getvalue()).hexdigest()}
    with open(os.path.join(CACHE, "index.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return out.getvalue(), entry


# --- Commons and Wikipedia ---

INFO = dict(prop="imageinfo", iiprop="url|size|extmetadata")


def plain(field): return re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", (field or {}).get("value", "")))).strip()


def describe(page):
    info = page["imageinfo"][0]
    meta = info.get("extmetadata", {})
    return {"title": page["title"], "page": info["descriptionurl"], "author": plain(meta.get("Artist"))[:120], "licence": plain(meta.get("LicenseShortName")),
            "licenceUrl": plain(meta.get("LicenseUrl")), "about": plain(meta.get("ImageDescription"))[:300], "size": [info["width"], info["height"]], "thumb": info.get("thumburl") or info.get("url")}


def show(pages):
    for p in pages:
        if "imageinfo" not in p or not p["title"].lower().endswith((".jpg", ".jpeg", ".png", ".tif", ".tiff")): continue
        d = describe(p)
        print(f'{d["title"]} | {d["size"][0]}x{d["size"][1]} | {d["licence"]} | {d["author"][:40]} | {d["about"][:110]}')


def search(text, count=12):
    show(sorted(ask(generator="search", gsrsearch=text + " filetype:bitmap", gsrnamespace=6, gsrlimit=count, **INFO).get("query", {}).get("pages", {}).values(), key=lambda p: p["index"]))


def article(title, count=40): show(ask(WIKIPEDIA, generator="images", titles=title, redirects=1, gimlimit=count, **INFO).get("query", {}).get("pages", {}).values())


def category(title, count=60):
    for m in ask(list="categorymembers", cmtitle="Category:" + title, cmlimit=count, cmtype="file|subcat")["query"]["categorymembers"]: print(m["title"])


def text(title, pattern=None):
    page = next(iter(ask(WIKIPEDIA, prop="extracts", explaintext=1, titles=title, redirects=1)["query"]["pages"].values()))
    for line in page.get("extract", "No such article").split("\n"):
        if line.strip() and (not pattern or re.search(pattern, line, re.I)): print(line)


# --- the Met ---

COLUMNS = {"Object ID": "id", "Object Number": "number", "Department": "department", "Object Name": "name", "Title": "title", "Culture": "culture", "Period": "period", "Object Date": "date", "Medium": "medium"}


def met_list():
    """The Met's own list, 300 MB, once for each machine: what is free of copyright is kept, packed"""
    path = os.path.join(CACHE, "met.csv.gz")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        print("Fetching the Met's list, some minutes, only this once", file=sys.stderr)
        csv.field_size_limit(1 << 24)
        with urllib.request.urlopen(urllib.request.Request(MET_LIST, headers=AGENT), timeout=120) as r, gzip.open(path + ".part", "wt", encoding="utf-8", newline="") as f:
            rows, out = csv.DictReader(io.TextIOWrapper(r, encoding="utf-8-sig", newline="")), csv.writer(f)
            if not {"Is Public Domain", *COLUMNS} <= set(rows.fieldnames or ()): sys.exit("The Met's list looks different from what was expected")
            out.writerow(COLUMNS.values())
            for row in rows:
                if row["Is Public Domain"] == "True": out.writerow(row[c] for c in COLUMNS)
        os.replace(path + ".part", path)
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f: yield from csv.DictReader(f)


def met(words, *more):
    count = next((int(m) for m in more if m.isdigit()), 20)
    only = dict(m.split("=", 1) for m in more if "=" in m)
    for row in met_list():
        line = " ".join(row.values()).lower()
        if all(w in line for w in words.lower().split()) and all(v.lower() in row[k].lower() for k, v in only.items()):
            print("met:%(id)s | %(name)s | %(title)s | %(culture)s | %(period)s | %(date)s | %(medium)s" % row)
            count -= 1
            if not count: return


def met_object(number):
    o = json.loads(fetch(MET + number))
    if not o.get("isPublicDomain") or not o.get("primaryImageSmall"): sys.exit(f"met:{number}: no picture without copyright")
    return {"title": o["title"], "page": o["objectURL"], "author": o.get("artistDisplayName") or o.get("culture", ""), "licence": "CC0", "licenceUrl": "https://creativecommons.org/publicdomain/zero/1.0/",
            "credit": f"The Metropolitan Museum of Art, {o['accessionNumber']}", "about": ", ".join(x for x in (o.get("objectName"), o.get("culture"), o.get("period"), o.get("objectDate"), o.get("medium"), o.get("dimensions")) if x)[:400], "thumb": o["primaryImageSmall"]}


# --- what one does with them ---

def get(title, folder, width=960):
    title = title.replace("_", " ")
    if title.startswith("met:"): body, about = picture(title, lambda: met_object(title[4:]), lambda d: d["thumb"])
    else:
        width = next((w for w in WIDTHS if w >= width), WIDTHS[-1])
        def asked():
            d = describe(next(iter(ask(titles=title, iiurlwidth=width, **INFO)["query"]["pages"].values())))
            if d["size"][0] <= width: d["thumb"] = f"https://commons.wikimedia.org/wiki/Special:FilePath/{urllib.parse.quote(title.split(':', 1)[-1])}"     # smaller than asked: as it is
            return d
        body, about = picture(title, asked, lambda d: d["thumb"])
    os.makedirs(folder, exist_ok=True)
    name = title.replace("met:", "Met ") + (" " + about["title"] if title.startswith("met:") else "") if title.startswith("met:") else title.split(":", 1)[-1].rsplit(".", 1)[0]
    path = os.path.join(folder, re.sub(r"[^A-Za-z0-9]+", "_", name)[:60] + ".jpg")
    with open(path, "wb") as f: f.write(body)
    with open(path[:-4] + ".json", "w", encoding="utf-8") as f: json.dump(about, f, indent=1, ensure_ascii=False)
    print(path, json.dumps(about, ensure_ascii=False))


def linear(c): return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def measure(path, boxes):
    import numpy as np
    from PIL import Image
    image = np.asarray(Image.open(path).convert("RGB"), float) / 255
    h, w = image.shape[:2]
    for i in range(0, len(boxes), 4):
        x0, y0, x1, y1 = boxes[i:i + 4]
        part = image[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].reshape(-1, 3)
        order = part[np.argsort(part @ (0.2126, 0.7152, 0.0722))]
        band = max(1, len(order) // 50)
        for name, q in (("p10", 0.1), ("median", 0.5), ("p90", 0.9)):
            at = int(q * (len(order) - 1))
            c = order[max(0, at - band):at + band + 1].mean(0)
            l = [linear(v) for v in c]
            print(f'{boxes[i:i + 4]} {name:6s} #{"".join(f"{int(v * 255 + .5):02x}" for v in c)} linear {l[0]:.3f} {l[1]:.3f} {l[2]:.3f} ratio {l[0] / max(l[1], 1e-4):.2f} 1 {l[2] / max(l[1], 1e-4):.2f}')


def main(args):
    if not args: return print(__doc__)
    command, *rest = args
    number = lambda k, usual: int(rest[k]) if len(rest) > k else usual
    if command == "search": search(rest[0], number(1, 12))
    elif command == "article": article(rest[0], number(1, 40))
    elif command == "category": category(rest[0], number(1, 60))
    elif command == "text": text(*rest[:2])
    elif command == "met": met(*rest)
    elif command == "get": get(rest[0], rest[1], number(2, 960))
    elif command == "measure": measure(rest[0], [float(v) for v in rest[1:]])
    elif command == "find": find(rest[0], number(1, 30))
    elif command == "know": know(rest[0])
    elif command == "share": share()
    else: sys.exit("No such command: " + command)


if __name__ == "__main__": main(sys.argv[1:])
