"""Small holy places and watchtowers of each people, where one model for all had put a Roman temple into an Indian town; schools and stores of those who live in tents, longhouses and under palms. touch/<Culture>/<name> goes before touch/<name>. Run as celtic.py."""
import random
from craft import L, box, carve, face, grid, lathe, lumps, modify, move, paint, place, pole, settle, slight, speckle
from timber import *
from masonry import *
from storeys import *
import masonry
import aksum
import ganondagan
import gelon
import gord
import han
import marae
import moche
import oppidum
import ordu
import parthia
import ptolemy
import sanchi
import teotihuacan
import williamsburg
from plazas import lawn

MODELS = {}


def model(*names):
    def register(make):
        make.sculpted = True
        for name in names: MODELS[name] = make
        return make
    return register


def disc(r, material, seed=1, oval=1.0):
    d = lathe([(r, -0.25), (r * 0.96, 0.07), (0, 0.11)], material, L(36, 15, 8), "ground", oval=oval)
    return [paint(d, lambda p, n: 1 + 0.16 * speckle(p, 0.9, seed))]


@model("touch/NorthEurope/shrine")
def grove():
    """Spring within a ring of stones, a carved post, rags on a thorn"""
    o = disc(2.4, M.turf, 1) + [lumps(lathe([(0.80, 0.05), (0.78, 0.45), (0.60, 0.45), (0.58, 0.15)], S.rubble, L(26, 11, 6), "rim"), 0.05, 0.3, 2), lathe([(0.62, 0.28), (0, 0.28)], S.water, L(22, 11, 6), "water")]
    for i in range(6): a = math.radians(30 + 60 * i); h = 1.0 + 0.45 * ((i * 5) % 3) / 2; o.append(lumps(box((0.46, 0.30, h + 0.3), (math.cos(a) * 1.75, math.sin(a) * 1.75, -0.25), M.rock, 0.07, turn=60 * i + 120, taper=0.78), 0.05, 0.35, 3 + i))
    return o + oppidum.carved_post(0, 1.15, 0, 2.7) + small_tree(1.5, 1.5, 2.5, seed=9) + [lathe([(0.10, 0), (0.07, 0.3), (0, 0.5)], M.fire, L(10, 5, 3), "fire", (0, -1.2, 0.1))]


@model("touch/EastEurope/shrine")
def idol():
    """Post with the head of a god in a ring of fires"""
    o = disc(2.3, M.earth, 11)
    h = 3.4
    o.append(lathe([(0.30, -0.3), (0.28, h * 0.5), (0.38, h * 0.56), (0.26, h * 0.64), (0.36, h * 0.74), (0.31, h * 0.9), (0.46, h * 0.92), (0.32, h), (0, h * 1.04)], M.pale, L(22, 9, 5), "god"))
    if L.fine: o += slight([lathe([(0.31, h * 0.40), (0.32, h * 0.46)], M.painted, L(22, 9, 5), "belt")]) + slight([box((0.07, 0.05, 0.07), (s * 0.11, -0.33, h * 0.80), M.dark) for s in (1, -1)])
    for i in range(6): a = 2 * math.pi * (i + 0.5) / 6; o += hearth(math.cos(a) * 1.65, math.sin(a) * 1.65, 0.28) + [lathe([(0.09, 0.1), (0.07, 0.25), (0, 0.45)], M.fire, L(10, 5, 3), "fire", (math.cos(a) * 1.65, math.sin(a) * 1.65, 0))]
    return o


@model("touch/Egypt/shrine")
def kiosk():
    """Open chapel of four painted columns over the image of a god"""
    o = [box((3.9, 3.9, 0.9), (0, 0, -0.5), S.sandstone, 0.03)] + flight(1.3, 0.4, 2, -1.95, 0.25, S.sandstone)
    for a in (1, -1):
        for b in (1, -1): o += column(a * 1.35, b * 1.35, 0.4, 2.3, 0.22, S.cream, "lotus", S.blue)
    o += [box((3.6, 3.6, 0.28), (0, 0, 2.7), S.sandstone), box((3.9, 3.9, 0.30), (0, 0, 2.98), S.white, 0.03, taper=1.05)] + [box((1.3, 1.3, 2.0), (0, 0.5, 0.4), S.sandstone), box((0.7, 0.08, 1.4), (0, -0.18, 0.5), M.dark)] + figure(0, -0.25, 0.5, 1.1, S.gold)
    return o + ([box((0.7, 0.08, 0.16), (0, -1.98, 3.02), S.gold)] if L.fine else [])


@model("touch/NearEast/shrine")
def fire_altar():
    """Four piers under a dome, the fire on its altar between them"""
    o = [box((3.9, 3.9, 0.8), (0, 0, -0.5), S.vaultbrick, 0.03)]
    body = box((3.1, 3.1, 2.1), (0, 0, 0.3), S.adobe, 0.03)
    if L.fine:
        for t in (0, 90): carve(body, box((1.5, 5, 1.2), (0, 0, 0.2), S.adobe, turn=t), move(lathe([(0, -2.5), (0.75, -2.5), (0.75, 2.5), (0, 2.5)], S.adobe, L(24, 10, 6), "bow"), (0, 0, 1.38), t, tilt=(90, 0)))
    else: o += [box((1.4, 3.14, 1.7), (0, 0, 0.3), M.dark)]
    o += [body, box((3.25, 3.25, 0.16), (0, 0, 2.35), S.turquoise), lathe([(1.40, 2.5), (1.36, 2.9), (1.0, 3.45), (0.45, 3.8), (0, 3.9)], S.vaultbrick, L(36, 14, 8), "dome")]
    return o + [lathe([(0.42, 0.3), (0.20, 0.45), (0.18, 0.95), (0.40, 1.05), (0, 1.05)], S.white, L(18, 8, 4), "altar"), lathe([(0.24, 1.05), (0.18, 1.3), (0, 1.8)], M.fire, L(14, 6, 4), "fire")]


@model("touch/EastAsia/shrine")
def earth_god():
    """Little hall of the god of the place, an incense burner before it, a wall behind"""
    o = [box((4.2, 4.0, 0.9), (0, 0, -0.6), S.slab, 0.03)] + place(framed(2.4, 1.6, 1.5, 3, (1,), S.red, 21, 0.3, False) + swept(2.4, 1.6, 1.8, 1.05, 0.6, 1.6, 0.26, seed=22), (0, 0.7, 0))
    return o + [lathe([(0.26, 0.3), (0.18, 0.5), (0.34, 0.85), (0.32, 1.05), (0, 1.0)], M.bronze, L(18, 8, 4), "censer", (0, -1.0, 0))] + small_tree(-1.6, -0.9, 2.3, 0.3, 23) + ([pole((0.05 * i, -1.0, 1.0), (0.05 * i, -1.0, 1.35), 0.015, S.red, sides=3) for i in (-2, 0, 2)] if L.fine else [])


@model("touch/SouthAsia/shrine")
def bodhi():
    """Old fig on its platform behind a railing, a stone seat, garlands, parasols"""
    o = [box((4.1, 4.1, 1.0), (0, 0, -0.6), S.redbrick, 0.03)] + sanchi.railing([(-1.9, -1.9), (-0.55, -1.9)], 0.4, 0.62, S.polished) + sanchi.railing([(0.55, -1.9), (1.9, -1.9), (1.9, 1.9), (-1.9, 1.9), (-1.9, -1.9)], 0.4, 0.62, S.polished) + flight(1.0, 0.4, 2, -2.05, 0.25, S.redbrick)
    return o + small_tree(0, 0.5, 4.3, 0.4, 31) + [box((1.2, 0.7, 0.45), (0, -0.7, 0.4), S.polished, 0.04), box((1.0, 0.06, 0.28), (0, -1.06, 0.5), S.ochre)] + sanchi.parasol(-1.0, -0.6, 2.3, 0.45, S.gold) + sanchi.parasol(1.0, -0.6, 2.1, 0.45) + person(0.3, -1.5, 180, S.ochre, z=0.4)


@model("touch/SubSaharan/shrine")
def spirit_house():
    """Altar of stone with a small stela, a hut of thatch open to the front"""
    with Plain(): hut = aksum.tukul(1.15, 1.3, 41)
    return disc(2.4, M.earth, 42) + place(hut, (0.5, 0.9, 0.05)) + aksum.stela(-1.35, 0.6, 3.2, 2, 43, 0.05) + [box((1.1, 0.7, 0.45), (-0.5, -1.2, 0), S.basalt, 0.05), lathe([(0.15, 0.45), (0.10, 0.6), (0, 0.9)], M.fire, L(12, 6, 4), "fire", (-0.5, -1.2, 0))] + jar(0.9, -1.4, 0.5)


@model("touch/Steppe/shrine")
def ovoo():
    """Heap of stones to which every passer-by adds one, poles with streamers in it"""
    o = disc(2.2, M.turf, 51)
    heap_ = lumps(lathe([(1.55, 0.0), (1.2, 0.55), (0.65, 1.05), (0, 1.35)], M.rock, L(36, 13, 7), "heap", smooth=False), 0.14, 0.4, 52); o.append(heap_)
    rnd = random.Random(53)
    for i in range(5):
        a = i * 1.3; x, y, h = math.cos(a) * 0.3, math.sin(a) * 0.3, rnd.uniform(2.4, 3.4)
        o.append(pole((x, y, 0.6), (x * 2.2, y * 2.2, h), 0.045, M.silver, sides=L(8, 4, 3)))
        if L.fine: o += slight([face([(x * 2.0, y * 2.0, h * q), (x * 2.0 + 0.42, y * 2.0 - 0.1, h * q - 0.05), (x * 2.0 + 0.40, y * 2.0 - 0.1, h * q - 0.45), (x * 2.0, y * 2.0, h * q - 0.35)], (S.blue, M.linen, S.ochre, S.blue, M.cloth)[(i + k) % 5]) for k, q in enumerate((0.95, 0.78))])
    return o + person(0.4, -1.9, 10, S.blue)


@model("touch/NorthAmerica/shrine")
def arbour():
    """Fire under an arbour of boughs, four posts for the four winds"""
    o = disc(2.3, M.earth, 61) + hearth(0, 0, 0.6) + [lathe([(0.20, 0.1), (0.15, 0.4), (0, 0.85)], M.fire, L(14, 6, 4), "fire")]
    for i in range(4):
        a = math.radians(45 + 90 * i); x, y = math.cos(a) * 1.9, math.sin(a) * 1.9
        o += [lathe([(0.15, -0.3), (0.14, 1.5), (0.22, 1.65), (0.22, 2.05), (0.13, 2.2), (0, 2.25)], M.pale, L(16, 7, 4), "post", (x, y, 0))] + (slight([lathe([(0.155, 0.6), (0.155, 0.85)], (S.red, M.dark, S.ochre, M.linen)[i], L(16, 7, 4), "band", (x, y, 0))]) if L.fine else [])
    return o + [pole((-1.3, -1.3, 0.22), (1.3, -1.3, 0.22), 0.18, M.bark, sides=L(10, 5, 3))] + person(0.9, 1.1, 200, S.blue) + person(-1.0, 0.8, 120, M.wool)


@model("touch/Mesoamerica/shrine")
def altar():
    """Altar of two tiers on a plaza, braziers at its corners"""
    o = teotihuacan.tier(3.4, 3.4, 0.9, signs=3) + teotihuacan.tier(2.2, 2.2, 0.8, 0.9, foot=False) + teotihuacan.stairs(1.0, -0.9, 1.7, 1.5, 6)
    o += [lathe([(0.26, 1.7), (0.18, 1.95), (0.34, 2.2), (0, 2.15)], S.volcanic, L(18, 8, 4), "brazier", (0, 0.2, 0)), lathe([(0.20, 2.15), (0.15, 2.4), (0, 2.9)], M.fire, L(14, 6, 4), "fire", (0, 0.2, 0))]
    return o + [q for s in (1, -1) for q in teotihuacan.serpent(s * 0.75, -2.2, 0.35, 0.24)]


@model("touch/Andes/shrine")
def huaca():
    """Rock carved by nature, honoured within a wall, offerings before it"""
    o = moche.terrace(3.9, 3.5, 0.6, 0, None, 0, seed=71) + [lumps(box((1.5, 1.1, 1.9), (0.1, 0.6, 0.5), M.rock, 0.25, taper=0.55), 0.16, 0.6, 72), box((1.3, 0.5, 0.10), (0, -0.6, 0.6), M.cloth)]
    return o + place(moche.ramp(1.0, 0, 0.6, 0.9), (0, -1.7, 0)) + jar(-0.5, -0.7, 0.45, 0.7) + jar(0.1, -0.7, 0.38, 0.7, S.mochewhite) + basket(0.55, -0.7, 0.18, 0.7)


@model("touch/Oceania/shrine")
def ahu():
    return [lumps(box((4.0, 3.2, 1.1), (0, 0, -0.7), S.lava, 0.08), 0.05, 0.4, 81), box((3.5, 2.7, 0.06), (0, 0, 0.38), S.coral)] + marae.tiki(0, 0.6, 2.7, 0.4) + marae.tiki(-1.1, 0.4, 1.7, 0.4) + marae.tiki(1.1, 0.4, 1.7, 0.4) + [box((1.3, 0.6, 0.35), (0, -0.8, 0.4), S.lava, 0.05)] + basket(0, -0.8, 0.2, 0.76, S.green)


@model("touch/America/shrine")
def bell():
    """Bell of the town under its own roof on the green"""
    o = lawn(4.2, 4.0, 91) + [box((2.2, 2.2, 0.5), (0, 0, 0), S.colonialbrick, 0.03)]
    o += [pole((a * 0.85, b * 0.85, 0.5), (a * 0.85, b * 0.85, 2.5), 0.10, S.whitepaint, sides=L(10, 5, 4)) for a in (1, -1) for b in (1, -1)] + [box((2.1, 0.16, 0.18), (0, 0, 2.35), S.whitepaint)] + hipped(1.9, 1.9, 2.5, 0.95, 0.3, S.shinglegrey, 92, 0.10, S.shinglegrey, step=0)
    return o + [lathe([(0.52, 1.15), (0.40, 1.40), (0.30, 1.85), (0.16, 2.15), (0, 2.2)], M.bronze, L(26, 10, 5), "bell")] + picket_(1.9)


def picket_(r): return williamsburg.picket([(-r, -r), (-0.5, -r)], 0.7) + williamsburg.picket([(0.5, -r), (r, -r)], 0.7)


for culture, make in {"EastEurope": gelon.tower, "Steppe": ordu.tower, "NorthAmerica": ganondagan.tower, "Oceania": marae.tower, "America": williamsburg.tower, "SouthAsia": sanchi.tower, "Mesoamerica": teotihuacan.tower,
                      "Andes": moche.tower, "SubSaharan": aksum.tower, "EastAsia": han.tower, "Egypt": ptolemy.tower, "NearEast": parthia.tower}.items():
    def scaled(make=make):
        """The tower of their walls, standing free and taller"""
        return place(make(), (0, 0, 0), 0, (0.82, 0.82, 1.18))
    scaled.sculpted = True
    MODELS[f"touch/{culture}/watchtower"] = scaled


@model("touch/Mesoamerica/stelae")
def king_stones():
    """Row of slabs with the portraits of kings, round altars before them"""
    o = [paint(box((9.8, 5.8, 1.15), (0, 0, -1.0), S.slab), lambda p, n: 1 + 0.10 * speckle(p, 1.2, 101))]
    for i, (x, h) in enumerate(((-3.6, 3.6), (-1.2, 4.9), (1.2, 4.3), (3.6, 3.3))):
        o += [box((1.25, 0.5, h), (x, 1.0, 0.1), S.travertine, 0.06, taper=0.94), lathe([(0.55, 0.1), (0.55, 0.5), (0, 0.52)], S.travertine, L(24, 10, 5), "altar", (x, -1.0, 0))]
        if L.fine: o += slight([box((0.55, 0.12, h * 0.42), (x, 0.72, h * 0.18), S.teored, 0.04), lathe([(0.17, h * 0.60), (0.19, h * 0.68), (0, h * 0.73)], M.clay, L(14, 7, 4), "head", (x, 0.72, 0)), box((0.95, 0.12, h * 0.18), (x, 0.73, h * 0.74), (S.jade, S.maize)[i % 2], 0.04)] + [box((0.14, 0.08, 0.16), (x + s * 0.50, 0.72, 0.5 + 0.34 * k), (S.teored, S.jade, S.maize)[k % 3]) for s in (1, -1) for k in range(int(h * 2.1))])
    return o + person(0.3, -2.2, 10, S.jade) + person(-2.2, -1.9, 330, M.linen)


# --- schools and stores ---

@model("Steppe/library")
def storyteller():
    """Tent of the singer of epics and of the scribe: a large felt with an awning, listeners in a half ring, stones with runes"""
    o = place(ordu.tent(2.35, 111, S.whitefelt, S.blue), (0, 1.2, 0)) + awning(0, -1.9, 0, 2.4, 1.3, 1.9, S.blue) + ordu.horsetails(2.9, 0.2, 4.0)
    for i, (x, h) in enumerate(((-2.9, 2.5), (3.3, 2.2))):
        o.append(lumps(box((0.62, 0.30, h), (x, -1.4, -0.2), M.rock, 0.06, taper=0.86), 0.03, 0.4, 112 + i))
        if L.fine: o += slight([box((0.05, 0.03, 0.16 + 0.05 * (k % 3)), (x - 0.14 + 0.14 * (k % 3), -1.57, 0.5 + 0.30 * (k // 3)), M.dark) for k in range(15)])
    return o + [q for i in range(5) for q in person(math.cos(math.radians(200 + 35 * i)) * 1.6, -2.4 + math.sin(math.radians(200 + 35 * i)) * 1.1, 180 - 35 * (i - 2), (S.blue, S.red, M.wool, S.ochre, M.linen)[i], 1.25)] + person(0, -1.9, 0, S.red)


@model("Steppe/granary")
def herders_store():
    """Carts with chests, sacks under felt, racks of dried curds and meat"""
    return yard_(121) + ordu.cart(-1.9, 1.2, 8, 122) + ordu.cart(2.0, 1.1, -12, 123) + rack(-2.4, -1.4, 10, 1.7, 1.5, M.wool) + rack(0.1, -1.7, -4, 1.7, 1.5, M.linen) + [box((1.1, 0.8, 0.55), (2.3, -1.3, 0), S.greyfelt, 0.14), box((0.9, 0.7, 0.45), (2.4, -1.3, 0.55), S.whitefelt, 0.14), box((1.0, 0.7, 0.6), (3.2, -0.8, 0), M.painted, 0.04)] + basket(1.3, -2.4, 0.32, 0, S.white) + person(-1.1, -2.4, 40, S.blue)


def yard_(seed): return aksum.yard_of(4.3, 0.74, seed)


@model("NorthAmerica/library")
def council_house():
    """Round house of the keepers of wampum: a wall of bark under a cone, belts on a pole before it"""
    o = [paint(lathe([(2.75, -0.5), (2.72, 0.0), (2.65, 2.0)], S.elmbark, L(48, 18, 9), "wall", smooth=False), dirty(2.0, 131, 0.5, 0.25))] + doorway(-2.62, 1.0, 1.6) + thatch(6.9, 6.9, 1.8, 4.9, courses=3, seed=132, sooty=True, belly=0.05, thick=0.34)
    for s in (1, -1):
        o += [pole((s * 2.6, -2.7, -0.2), (s * 2.6, -2.7, 2.5), 0.08, M.oak, sides=L(8, 4, 3)), pole((s * 2.6 - 0.75, -2.7, 2.25), (s * 2.6 + 0.75, -2.7, 2.25), 0.05, M.oak, sides=L(8, 4, 3))]
        if L.fine: o += slight([q for k in range(3) for q in [box((0.34, 0.04, 1.05 + 0.2 * (k % 2)), (s * 2.6 - 0.48 + 0.48 * k, -2.74, 1.15 - 0.2 * (k % 2)), (S.wampum, M.linen, S.wampum)[k])] + [box((0.16, 0.03, 0.16), (s * 2.6 - 0.48 + 0.48 * k, -2.77, 1.35 + 0.35 * j), (M.linen, S.wampum, M.linen)[k]) for j in range(2)]])
    return o + person(0.6, -3.5, 20, S.blue) + person(-0.7, -3.7, 330, M.wool)


@model("NorthAmerica/granary")
def maize_store():
    """Maize in a loft of bark on posts, braids drying, pits lined with bark"""
    o = yard_(141)
    loft = [pole((a * 1.3, b * 0.85, -0.3), (a * 1.3, b * 0.85, 1.3), 0.14, M.oak, sides=L(10, 5, 3)) for a in (1, -1) for b in (1, -1)] + [box((3.1, 2.2, 0.14), (0, 0, 1.2), M.silver)] + place(ganondagan.longhouse(3.0, 2.0, 1.9, 142, door=False, smoke=False), (0, 0, 1.3)) + ([pole((s * 0.25 + 1.9, -1.0, 0), (s * 0.25 + 1.55, -0.6, 1.35), 0.05, M.pale, sides=3) for s in (1, -1)] if L.fine else [])
    return o + place(loft, (-1.3, 0.8, 0), 4) + ganondagan.corn(2.2, 0.7, 2.0, -14, 143) + ganondagan.corn(1.5, -1.3, 1.8, 6, 144) + [lathe([(0.55, -0.05), (0.50, 0.14), (0, 0.24)], S.elmbark, L(18, 8, 5), "lid", (x, y, 0)) for x, y in ((-1.9, -1.7), (-0.7, -2.1))] + basket(0.4, -2.2, 0.34, 0, M.grain) + basket(-2.8, -1.2, 0.3, 0, S.squash) + person(0.4, -0.9, 40, S.blue)


@model("Oceania/library")
def navigators():
    """House of the navigators: an open hall, a chart of sticks and shells, a stone canoe to learn the stars in"""
    o = marae.paepae(7.0, 5.2, 0.35, 151) + place(marae.fale(5.2, 3.3, 1.75, 2.3, 0.37, 152, blinds=False), (0, 0.5, 0))
    if L.fine:
        chart = [pole((-0.8, 0, z), (0.8, 0, z + 0.15 * (i % 2)), 0.025, M.pale, sides=3) for i, z in enumerate((0.6, 0.95, 1.3, 1.65))] + [pole((x, 0, 0.45), (x + 0.2, 0, 1.85), 0.025, M.pale, sides=3) for x in (-0.7, -0.25, 0.2, 0.6)] + [lathe([(0.06, 0), (0, 0.06)], M.linen, L(10, 5, 3), "shell", (x, -0.03, z)) for x, z in ((-0.4, 0.95), (0.3, 1.3), (0.1, 0.62), (0.5, 1.68))]
        o += slight(place(chart, (-2.5, -2.3, 0.1), 15))
    return o + marae.small_canoe(1.9, -2.4, 12, 3.0) + person(-1.2, -2.6, 330, S.tapa) + person(0.1, -2.5, 30, S.red) + marae.coco(3.4, 1.9, 5.4, 153)


@model("Oceania/granary")
def yam_house():
    """Yam houses on stilts with tall painted gables, taro pits"""
    o = yard_(161)
    for i, (x, a) in enumerate(((-1.9, 6), (1.2, -8))):
        t = [pole((p * 0.75, q * 0.95, -0.3), (p * 0.75, q * 0.95, 0.9), 0.13, M.oak, sides=L(10, 5, 3)) for p in (1, -1) for q in (1, -1)] + [box((2.0, 2.5, 0.14), (0, 0, 0.85), M.pale)]
        t += [pole((p * 0.78, q * 1.1, 1.06 + 0.19 * k), (p * 0.78, -q * 1.1, 1.06 + 0.19 * k), 0.07, M.silver, sides=L(8, 3, 3)) for p in (1, -1) for q in (1, -1)[:1] for k in range(L(5, 5, 1))] + [box((1.5, 2.1, 0.95), (0, 0, 1.0), M.grain)]
        t += place(gable_thatch(2.2, 2.5, 1.85, 4.2, 162 + i, 0.22, 2 if L.fine else 1, 0.1, over=0.25, sag=-0.25, material=S.pandanus), (0, 0, 0), 90) + [face([(-0.95, -1.12, 1.95), (0.95, -1.12, 1.95), (0, -1.12, 3.95)], S.redcarving)] + (slight([move(lathe([(0.24, 0), (0.20, 0.04), (0, 0.05)], M.linen, L(16, 8, 5), "sign"), (0, -1.14, 2.6), tilt=(90, 0))]) if L.fine else [])
        o += place(t, (x, 0.6, 0), a)
    return o + basket(0.0, -1.8, 0.34, 0, S.green) + basket(-0.7, -2.1, 0.28, 0, M.bark) + [lathe([(0.5, -0.02), (0.42, 0.10), (0, 0.18)], S.palmmat, L(16, 8, 5), "lid", (2.6, -1.5, 0))] + person(0.9, -2.0, 300, S.tapa)


if __name__ == "__main__":
    import family
    family.main("places", MODELS)
