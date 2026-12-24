"""What moves about on worked land, and what stands around while something is being built. See docs/ios-port/3D-improvements.md, "Life on the land".

Whatever moves looks along x and stands on y = 0; Kotlin carries it along its way (Walker) or turns it (Mover, names in "part-").
"""
import math
from cultures import BRICK, CHIMNEY, GREYTILE, SLATE, WHITE
from houses import DARK, STONE, TIMBER
from land import BAY, IRON, OX, RED, WATTLE, beast, man, tyre
from mesh import Paint, FOOT
from wonders import STEEL
from works import ROCK, HAY, OLD_WOOD, WOOD, heap, wheel, work

SACK = Paint("cloth", (0.86, 0.76, 0.58))
LOAD = Paint("cloth", (0.92, 0.86, 0.72))


# --- wheels ---

@work("part-waterwheel")
def waterwheel(m):
    """Two rims with boards between them, around z"""
    for z in (-0.007, 0.007): wheel(m, 0, 0, z, 0.040, 8, WOOD.shade(1.25))
    for i in range(12 if m.fine else 6):
        a = i * 2 * math.pi / (12 if m.fine else 6)
        x, y = math.cos(a), math.sin(a)
        m.sheet((x * 0.030, y * 0.030, -0.007), (x * 0.030, y * 0.030, 0.007), (x * 0.041, y * 0.041, 0.007), (x * 0.041, y * 0.041, -0.007), WOOD)
        m.sheet((x * 0.030, y * 0.030, 0.007), (x * 0.030, y * 0.030, -0.007), (x * 0.041, y * 0.041, -0.007), (x * 0.041, y * 0.041, 0.007), WOOD.shade(0.8))


@work("part-headwheel")
def headwheel(m):
    """Over a shaft: only four spokes, or nobody would see it turn"""
    for z in (-0.0065, 0.0065): wheel(m, 0, 0, z, 0.018, 4)


def disc(m, x, z, r, paint=WOOD):
    """A wheel that is seen from outside only: small and on the move, spokes would be lost"""
    n = 9 if m.fine else 5
    out = 1 if z > 0 else -1
    ring = [(x - out * math.sin(-k * 2 * math.pi / n) * r, r + math.cos(k * 2 * math.pi / n) * r, z) for k in range(n)]
    m.face(ring[::-1], [(0.01 + 0.01 * (k % 2), 0.5) for k in range(n)], paint, (0, 0, out))


# --- people and their beasts ---

def carrier(m, cloth, hat=None):
    man(m, 0, 0, cloth, 0.036)
    if hat: m.lathe([(0.0095, 0.033), (0.0045, 0.036), (0, 0.040)], 6, hat)


@work("hand")
def hand(m):
    """With a basket on the shoulder"""
    carrier(m, (0.86, 0.74, 0.54))
    m.lathe([(0.004, 0.030), (0.007, 0.038), (0, 0.040)], 6, WATTLE, 0, 0, 0.007)


@work("EastAsia/hand", "SouthAsia/hand")
def rice_hand(m): carrier(m, (0.42, 0.50, 0.62), HAY)


@work("hand@2")
def reaper(m):
    """With a hoe"""
    carrier(m, (0.54, 0.42, 0.32), HAY.shade(0.9))
    m.bar((0.012, -0.002, 0.007), (-0.008, 0.036, 0.007), 0.0012, TIMBER, sides=3)
    m.box(0.007, 0.002, 0.005, IRON, 0.013, 0, 0.007)


@work("hand@5")
def labourer(m): carrier(m, (0.32, 0.42, 0.62), Paint("metal", (0.96, 0.78, 0.20)))


def cartwheels(m, xs, r=0.015, w=0.017):
    for x in xs:
        for s in (-1, 1): disc(m, x, s * w, r, WOOD.shade(0.8))


@work("cart")
def ox_cart(m):
    """A solid two-wheeled cart behind an ox, its driver walking"""
    beast(m, 0.056, OX, "cow", 0.046, 0)
    for s in (-1, 1): m.bar((0.060, 0.024, s * 0.011), (-0.052, 0.018, s * 0.012), 0.0018, WOOD, sides=3)
    m.box(0.044, 0.012, 0.026, WOOD, -0.034, 0.016, 0)
    for x, h in ((-0.046, 0.013), (-0.034, 0.016), (-0.022, 0.012)): m.lathe([(0.0095, 0.026), (0.0095, 0.026 + h * 0.7), (0, 0.026 + h)], 6, SACK.shade(0.9 + h * 8), x)
    cartwheels(m, (-0.034,))
    man(m, 0.030, 0.026, (0.72, 0.44, 0.30))


@work("NearEast/cart", "Egypt/cart", "Steppe/cart")
def caravan(m):
    """Three camels in a line with bales on both sides, a man in front"""
    man(m, 0.118, 0.004, (0.92, 0.88, 0.78), 0.038)
    for i, x in enumerate((0.066, -0.010, -0.086)):
        beast(m, 0.056, Paint("felt", (0.80, 0.62, 0.42)).shade(1 - 0.08 * i), "camel", x, 0.004 * (-1) ** i)
        for s in (-1, 1): m.box(0.020, 0.014, 0.009, (RED if i == 1 else SACK).shade(1 - 0.1 * i), x - 0.004, 0.034, s * 0.013 + 0.004 * (-1) ** i)


@work("Andes/cart")
def llamas(m):
    man(m, -0.080, 0.012, (0.74, 0.26, 0.24))
    for i, x in enumerate((0.056, 0.008, -0.040)):
        beast(m, 0.038, Paint("felt", (0.90, 0.80, 0.66)).shade(1 - 0.12 * i), "llama", x, 0.006 * (-1) ** i)
        m.box(0.014, 0.008, 0.018, RED.shade(1.1 - 0.15 * i), x - 0.002, 0.026, 0.006 * (-1) ** i)


@work("Oceania/cart", "Mesoamerica/cart", "NorthAmerica/cart", "SubSaharan/cart")
def porters(m):
    """No draught animals here: people with loads on their heads"""
    for i, x in enumerate((0.052, 0.018, -0.016, -0.050)):
        z = 0.004 * (-1) ** i
        man(m, x, z, ((0.86, 0.80, 0.68), (0.72, 0.34, 0.26), (0.88, 0.70, 0.36), (0.50, 0.56, 0.44))[i], 0.037)
        m.lathe([(0.0055, 0.037), (0.0085, 0.044), (0, 0.047)], 6, WATTLE.shade(0.9 + 0.1 * (i % 2)), x, 0, z)


@work("cart@3")
def carrier_wagon(m):
    """Two horses, four wheels, a tilt of canvas"""
    for s in (-1, 1): beast(m, 0.050, BAY.shade(1 + 0.16 * s), "horse", 0.056, s * 0.012)
    m.bar((0.074, 0.028, 0), (0.002, 0.018, 0), 0.0018, WOOD, sides=3)
    m.box(0.062, 0.012, 0.028, TIMBER.shade(1.3), -0.036, 0.016, 0)
    m.vault(0.056, 0.028, 0.028, 0.024, LOAD, LOAD.shade(0.7), -0.038, 0)
    cartwheels(m, (-0.056, -0.014), 0.013, 0.017)
    man(m, 0.000, 0, (0.30, 0.34, 0.42), 0.022)


@work("cart@5")
def lorry(m):
    cab = Paint("metal", (0.24, 0.42, 0.62))
    m.box(0.074, 0.006, 0.022, IRON, -0.002, 0.012, 0)
    m.box(0.018, 0.022, 0.024, cab, 0.026, 0.014, 0)
    m.box(0.013, 0.012, 0.020, cab.shade(0.9), 0.042, 0.012, 0)
    m.box(0.002, 0.009, 0.019, DARK, 0.0358, 0.025, 0)
    m.box(0.050, 0.026, 0.026, LOAD, -0.014, 0.017, 0)
    for s in (-1, 1):
        for x in (-0.026, 0.038): tyre(m, x, s * 0.012, 0.0095, 0.005)


@work("cart@6")
def container_lorry(m):
    cab = Paint("metal", (0.90, 0.92, 0.94))
    m.box(0.112, 0.005, 0.022, IRON, -0.012, 0.012, 0)
    m.box(0.020, 0.032, 0.025, cab, 0.042, 0.014, 0)
    m.box(0.002, 0.011, 0.021, DARK, 0.0525, 0.030, 0)
    m.box(0.084, 0.030, 0.026, Paint("metal", (0.80, 0.34, 0.20)), -0.024, 0.017, 0)
    for s in (-1, 1):
        for x in (-0.056, -0.040, 0.040): tyre(m, x, s * 0.012, 0.0095, 0.005)


# --- railway, 0.16 a car ---

@work("engine")
def locomotive(m):
    """Boiler, stack, dome, cab, cowcatcher; the tender belongs to it"""
    green = Paint("metal", (0.18, 0.34, 0.26))
    black = Paint("metal", (0.20, 0.20, 0.22))
    m.box(0.122, 0.008, 0.026, black, 0.016, 0.014, 0)
    n = 10 if m.fine else 6
    for i in range(n):
        a, b = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n
        p = lambda t, x: (x, 0.036 + math.cos(t) * 0.0135, math.sin(t) * 0.0135)
        m.sheet(p(a, 0.004), p(b, 0.004), p(b, 0.074), p(a, 0.074), green)
        m.face([(0.074, 0.036, 0), p(a, 0.074), p(b, 0.074)], [(0, 0), (.01, 0), (.01, .01)], black, (1, 0, 0))
    m.lathe([(0.005, 0.046), (0.0045, 0.062), (0.0085, 0.070), (0.005, 0.070)], 8, black, 0.062)
    m.lathe([(0.006, 0.047), (0.006, 0.054), (0, 0.059)], 8, Paint("metal", (0.90, 0.70, 0.28)), 0.036)
    m.box(0.024, 0.038, 0.029, RED, -0.010, 0.020, 0)
    m.box(0.030, 0.003, 0.033, black, -0.010, 0.058, 0)
    m.box(0.010, 0.011, 0.0295, DARK, -0.010, 0.042, 0)
    m.box(0.040, 0.022, 0.026, green, -0.056, 0.014, 0, top=Paint("rock", (0.14, 0.14, 0.15)))
    for s in (-1, 1):
        for x, r in ((0.062, 0.007), (0.038, 0.012), (0.012, 0.012), (-0.046, 0.008), (-0.066, 0.008)): disc(m, x, s * 0.0145, r, RED.shade(0.9))


@work("engine@6")
def diesel(m):
    red = Paint("metal", (0.80, 0.22, 0.16))
    m.box(0.136, 0.008, 0.028, IRON, 0, 0.010, 0)
    m.box(0.136, 0.034, 0.030, red, 0, 0.018, 0, top=Paint("metal", (0.60, 0.62, 0.64)))
    m.box(0.137, 0.006, 0.0306, WHITE, 0, 0.026, 0)
    for s in (-1, 1): m.box(0.002, 0.010, 0.024, DARK, s * 0.0682, 0.038, 0)
    for x in (-0.040, 0.040): m.box(0.034, 0.010, 0.022, DARK, x, 0.002, 0)


@work("car")
def coach(m):
    """Wooden carriage with a row of windows"""
    m.box(0.124, 0.006, 0.026, IRON, 0, 0.012, 0)
    m.box(0.120, 0.030, 0.029, Paint("planks", (0.62, 0.30, 0.22)), 0, 0.018, 0)
    m.vault(0.124, 0.030, 0.048, 0.008, Paint("metal", (0.46, 0.46, 0.48)), DARK, 0, 0)
    for i in range(6): m.box(0.012, 0.012, 0.0302, Paint("ribbon", (0.9, 0.95, 1.0)), -0.045 + i * 0.018, 0.030, 0)
    for s in (-1, 1):
        for x in (-0.044, 0.044): disc(m, x, s * 0.0135, 0.008, IRON)


@work("truckload")
def goods_wagon(m):
    """Open wagon full of coal"""
    m.box(0.112, 0.006, 0.026, IRON, 0, 0.012, 0)
    m.box(0.110, 0.018, 0.029, OLD_WOOD, 0, 0.018, 0, top=Paint("rock", (0.16, 0.16, 0.17)))
    for x in (-0.034, 0.0, 0.034): m.lathe([(0.020, 0.034), (0.010, 0.043), (0, 0.046)], 7, Paint("rock", (0.18, 0.18, 0.19)), x)
    for s in (-1, 1):
        for x in (-0.036, 0.036): disc(m, x, s * 0.0135, 0.008, IRON)


@work("car@6", "truckload@6")
def container_wagon(m):
    m.box(0.128, 0.006, 0.026, IRON, 0, 0.012, 0)
    for x, c in ((-0.032, (0.22, 0.46, 0.68)), (0.032, (0.86, 0.60, 0.20))): m.box(0.060, 0.030, 0.028, Paint("metal", c), x, 0.018, 0)
    for x in (-0.046, 0.046): m.box(0.026, 0.010, 0.022, DARK, x, 0.002, 0)


# --- what belongs to roads and railways: Roads.kt puts it where they end, meet or cross water ---

BALLAST = Paint("rock", (0.62, 0.60, 0.57))
SIGNAL = Paint("metal", (0.86, 0.20, 0.15))
KERB = Paint("ashlar", (0.90, 0.88, 0.82))


def bench(m, x, z):
    m.box(0.016, 0.002, 0.005, WOOD, x, 0.0185, z)
    m.box(0.014, 0.006, 0.001, WOOD, x, 0.0200, z + 0.0025)


def clock_and_lamps(m, xs, z, h=0.040):
    for x in xs:
        m.bar((x, 0.012, z), (x, 0.012 + h, z), 0.0011, DARK, sides=3)
        m.lathe([(0.0032, 0.010 + h), (0.0036, 0.015 + h), (0, 0.018 + h)], 5, Paint("ribbon", (1.0, 0.94, 0.72)), x, 0, z)


@work("halt")
def halt(m):
    """Station of the age of steam: a brick house with a pitched roof, an awning on iron posts, a platform. The track is at z = -0.111."""
    m.box(0.250, 0.012, 0.062, KERB.shade(0.86), 0, 0, -0.052, top=Paint("paving", (0.86, 0.82, 0.76)), foot=FOOT)
    m.box(0.250, 0.0014, 0.004, WHITE, 0, 0.012, -0.079)
    m.box(0.112, 0.046, 0.044, BRICK, 0, 0, 0.001, foot=FOOT)
    m.gable(0.112, 0.044, 0.046, 0.024, SLATE, BRICK, z=0.001)
    # A gabled middle, higher than the wings
    m.box(0.034, 0.058, 0.050, BRICK.shade(1.08), 0, 0, 0.001, foot=FOOT)
    m.gable(0.050, 0.034, 0.058, 0.020, SLATE, BRICK.shade(1.08), z=0.001, turn=math.pi / 2)
    for s in (-1, 1):
        m.box(0.007, 0.020, 0.007, CHIMNEY, s * 0.044, 0.060, 0.006)
        for x in (0.026, 0.044):
            for z in (-0.0214, 0.0234): m.box(0.008, 0.018, 0.001, Paint("ribbon", (0.95, 0.97, 1.0)), s * x, 0.018, z)
    for z in (-0.0245, 0.0265):
        m.box(0.011, 0.024, 0.001, DARK, 0, 0.012, z)
        m.box(0.008, 0.008, 0.001, WHITE, 0, 0.050, z)
    # The awning
    m.slope((0.080, 0.036, -0.066), (-0.080, 0.036, -0.066), (-0.080, 0.042, -0.021), (0.080, 0.042, -0.021), Paint("metal", (0.42, 0.52, 0.48)), 0.002)
    m.box(0.160, 0.005, 0.001, WHITE, 0, 0.031, -0.0665)
    for x in (-0.072, -0.024, 0.024, 0.072): m.bar((x, 0.012, -0.062), (x, 0.037, -0.062), 0.0014, Paint("metal", (0.20, 0.32, 0.28)), sides=4)
    if m.fine:
        for x in (-0.048, 0.048): bench(m, x, -0.028)
        clock_and_lamps(m, (-0.106, 0.106), -0.040)
        # Luggage and those who wait
        m.box(0.012, 0.008, 0.008, WOOD, 0.092, 0.012, -0.056)
        m.box(0.008, 0.006, 0.007, RED, 0.082, 0.012, -0.050)
    for x, z, c in ((-0.092, -0.060, (0.30, 0.34, 0.46)), (-0.010, -0.068, (0.62, 0.30, 0.28)), (0.036, -0.054, (0.30, 0.30, 0.32))):
        with m.at(0, 0, 0.012): man(m, x, z, c, 0.030)


@work("EastAsia/halt")
def halt_east(m):
    """Timber hall under a tiled hipped roof"""
    red = Paint("planks", (0.66, 0.28, 0.20))
    m.box(0.250, 0.012, 0.062, KERB.shade(0.80), 0, 0, -0.052, top=Paint("paving", (0.82, 0.80, 0.76)), foot=FOOT)
    m.box(0.118, 0.012, 0.050, KERB.shade(0.7), 0, 0, 0.002, foot=FOOT)
    m.box(0.108, 0.028, 0.040, WHITE, 0, 0.012, 0.001)
    for x in (-0.054, -0.027, 0.0, 0.027, 0.054):
        for z in (-0.0195, 0.0215): m.box(0.003, 0.028, 0.003, red, x, 0.012, z)
    for x in (-0.040, -0.0135, 0.0135, 0.040): m.box(0.016, 0.018, 0.001, DARK.shade(1.8), x, 0.014, -0.0195)
    m.hip(0.120, 0.052, 0.040, 0.024, GREYTILE, over=0.012)
    m.slope((0.080, 0.032, -0.066), (-0.080, 0.032, -0.066), (-0.080, 0.039, -0.022), (0.080, 0.039, -0.022), GREYTILE.shade(0.9), 0.002)
    for x in (-0.072, -0.024, 0.024, 0.072): m.bar((x, 0.012, -0.061), (x, 0.034, -0.061), 0.0015, red, sides=4)
    if m.fine: clock_and_lamps(m, (-0.106, 0.106), -0.040, 0.032)
    for x, z, c in ((-0.092, -0.060, (0.30, 0.34, 0.46)), (0.036, -0.054, (0.66, 0.62, 0.52))):
        with m.at(0, 0, 0.012): man(m, x, z, c, 0.030)


@work("halt@6")
def halt_modern(m):
    """Concrete, glass and a wing of a roof"""
    concrete = Paint("plaster", (0.80, 0.80, 0.80))
    m.box(0.300, 0.012, 0.066, concrete, 0, 0, -0.050, top=Paint("paving", (0.78, 0.79, 0.80)), foot=FOOT)
    m.box(0.300, 0.0014, 0.004, Paint("plaster", (0.98, 0.82, 0.22)), 0, 0.012, -0.076)
    m.box(0.130, 0.030, 0.030, Paint("ribbon", (0.80, 0.92, 1.0)), 0, 0.012, 0.006, foot=FOOT)
    m.box(0.020, 0.052, 0.032, concrete.shade(0.9), 0.072, 0, 0.006, foot=FOOT)
    m.slope((0.120, 0.050, -0.074), (-0.120, 0.050, -0.074), (-0.120, 0.044, 0.028), (0.120, 0.044, 0.028), WHITE, 0.004)
    for x in (-0.090, -0.030, 0.030, 0.090): m.bar((x, 0.012, -0.030), (x, 0.047, -0.034), 0.0018, STEEL, sides=4)
    m.box(0.024, 0.009, 0.002, Paint("metal", (0.16, 0.30, 0.62)), -0.124, 0.034, -0.040)
    m.bar((-0.124, 0.012, -0.040), (-0.124, 0.036, -0.040), 0.0012, STEEL, sides=3)
    for x, z, c in ((-0.050, -0.060, (0.30, 0.44, 0.62)), (0.010, -0.066, (0.78, 0.34, 0.30)), (0.058, -0.056, (0.32, 0.32, 0.34))):
        with m.at(0, 0, 0.012): man(m, x, z, c, 0.030)


@work("buffer")
def buffer_stop(m):
    """The end of a track that comes from +x: a heap of ballast, two raked struts and a red beam with its buffers"""
    heap(m, -0.022, 0, 0.026, 0.012, BALLAST)
    for s in (-1, 1):
        m.bar((-0.026, 0.001, s * 0.0135), (0.002, 0.024, s * 0.0135), 0.0022, IRON, sides=4)
        m.bar((0.002, -0.004, s * 0.0135), (0.002, 0.026, s * 0.0135), 0.0024, IRON, sides=4)
        m.box(0.007, 0.006, 0.006, DARK, 0.008, 0.018, s * 0.0110)
    m.box(0.005, 0.009, 0.042, SIGNAL, 0.003, 0.0165, 0)
    for s in (-1, 1): m.box(0.0054, 0.0092, 0.007, WHITE, 0.003, 0.0165, s * 0.0135)


@work("crossing")
def level_crossing(m):
    """Boards between and beside the rails for a road that comes along z; a gate at each side, open for the road"""
    for z, d in ((0, 0.018), (-0.024, 0.014), (0.024, 0.014)): m.box(0.120, 0.0040, d, TIMBER.shade(1.5), 0, -0.001, z, foot=-0.004)
    for s in (-1, 1):
        x, z = s * 0.070, s * 0.046
        m.box(0.007, 0.024, 0.007, WHITE, x, 0, z, foot=FOOT)
        m.box(0.0075, 0.004, 0.0075, SIGNAL, x, 0.019, z)
        # The barrier points up and a little inwards
        a, b = (x, 0.018, z), (x - s * 0.018, 0.078, z)
        for i in range(5):
            p = lambda t: tuple(q + (r - q) * t for q, r in zip(a, b))
            m.bar(p(i / 5), p((i + 1) / 5), 0.0018, SIGNAL if i % 2 else WHITE, sides=4)


# --- tunnels: the track comes out along +x ---

@work("portal")
def portal(m):
    """Stone front a little wider than the track, wing walls that hold the sides of the cut"""
    stone = STONE.shade(0.92)
    m.arch(0.150, 0.170, 0.030, 0.100, 0.130, stone, foot=-0.03, turn=math.pi / 2, parts=8)
    for s in (-1, 1): m.box(0.034, 0.24, 0.085, stone.shade(0.96), 0, -0.05, s * 0.117)
    m.box(0.030, 0.026, 0.150, stone, 0, 0.170, 0)
    m.box(0.046, 0.014, 0.330, stone.shade(1.12), 0, 0.194, 0)
    m.box(0.038, 0.024, 0.020, stone.shade(1.2), 0, 0.122, 0)
    # Darkness
    m.sheet((-0.012, -0.03, 0.055), (-0.012, -0.03, -0.055), (-0.012, 0.142, -0.055), (-0.012, 0.142, 0.055), Paint("rock", (0.05, 0.05, 0.06)))
    for s in (-1, 1):
        for i, h in enumerate((0.150, 0.100, 0.055)): m.box(0.050, h + 0.05, 0.020, stone.shade(0.9), 0.040 + i * 0.049, -0.05, s * (0.112 + i * 0.010))


@work("portal@6")
def portal_modern(m):
    concrete = Paint("plaster", (0.74, 0.74, 0.73))
    m.arch(0.150, 0.170, 0.030, 0.110, 0.135, concrete, foot=-0.03, turn=math.pi / 2, parts=8)
    for s in (-1, 1): m.box(0.030, 0.23, 0.085, concrete, 0, -0.05, s * 0.117)
    m.box(0.030, 0.014, 0.150, concrete, 0, 0.170, 0)
    m.box(0.056, 0.012, 0.330, concrete.shade(1.1), 0.010, 0.182, 0)
    m.sheet((-0.012, -0.03, 0.060), (-0.012, -0.03, -0.060), (-0.012, 0.146, -0.060), (-0.012, 0.146, 0.060), Paint("rock", (0.05, 0.05, 0.06)))
    for s in (-1, 1): m.box(0.130, 0.14, 0.018, concrete.shade(0.92), 0.075, -0.05, s * 0.118)


# --- torn up by enemies: along x, the way itself has a hole there ---

@work("crater")
def crater(m):
    """The ground cannot be dug here, so its rim is heaped up around a dark middle"""
    earth = Paint("dirt", (0.47, 0.42, 0.37))
    m.lathe([(0.090, -0.008), (0.060, 0.007), (0.050, 0.008), (0.030, 0.002)], 11 if m.fine else 7, earth)
    m.disc(0.032, 0.0025, Paint("dirt", (0.22, 0.19, 0.17)), 11 if m.fine else 7)
    for i in range(7 if m.fine else 3):
        a, r = i * 2.4 + 0.3, 0.066 + 0.024 * (i % 3)
        m.box(0.012 - 0.002 * (i % 3), 0.009, 0.010, ROCK.shade(0.7 + 0.1 * (i % 4)), math.cos(a) * r, -0.001, math.sin(a) * r, turn=a * 1.7)


@work("tornrails")
def torn_rails(m):
    """Two rails wrenched up and bent aside, sleepers thrown about"""
    rust = Paint("metal", (0.52, 0.36, 0.28))
    for s, path in ((-1, ((-0.120, 0.004, 0), (-0.055, 0.012, 0.004), (-0.005, 0.040, 0.016), (0.026, 0.074, 0.034))),
                    (1, ((0.120, 0.004, 0), (0.060, 0.010, 0.006), (0.012, 0.030, 0.026), (-0.022, 0.036, 0.062)))):
        q = [(x, y, s * (0.020 + z)) for x, y, z in path]
        for a, b in zip(q, q[1:]): m.bar(a, b, 0.0034, rust, sides=4)
    for x, z, turn, y in ((-0.075, 0.058, 0.5, 0), (-0.030, -0.064, 1.1, 0), (0.020, 0.010, 0.4, 0.002), (0.050, -0.050, -0.5, 0), (0.034, 0.024, 1.3, 0.008), (0.092, 0.064, 0.1, 0), (-0.014, 0.040, 2.4, 0.004)):
        m.box(0.012, 0.007, 0.066, TIMBER.shade(0.9 + 3 * abs(x)), x, y, z, turn=turn)


@work("tornroad")
def torn_road(m):
    """Stones heaved out, a cart that did not get through"""
    for i in range(12 if m.fine else 6):
        a, r = i * 2.4, 0.024 + 0.0075 * i
        m.box(0.018 - 0.003 * (i % 3), 0.010, 0.014, ROCK.shade(0.75 + 0.08 * (i % 4)), math.cos(a) * r, -0.001, math.sin(a) * r * 0.8, turn=a)
    burnt = OLD_WOOD.shade(0.5)
    m.bar((-0.052, 0.004, 0.018), (0.000, 0.036, 0.004), 0.0034, burnt, sides=4)
    m.bar((-0.046, 0.003, -0.018), (0.010, 0.026, -0.014), 0.0034, burnt, sides=4)
    m.box(0.050, 0.004, 0.030, burnt, 0.010, 0.012, -0.004, turn=0.5)
    wheel(m, 0.036, 0.016, 0.026, 0.018, 8, burnt.shade(1.3))


@work("tornroad@5")
def torn_asphalt(m):
    """Slabs on edge"""
    slab = Paint("plaster", (0.42, 0.42, 0.43))
    for x, z, turn, h in ((-0.050, 0.030, 0.4, 0.020), (-0.030, -0.036, 1.2, 0.028), (0.028, 0.040, -0.6, 0.024), (0.046, -0.022, 0.2, 0.016), (0.000, 0.000, 0.9, 0.011)):
        m.box(0.044, h, 0.010, slab.shade(0.8 + 8 * h), x, -0.002, z, turn=turn)
        m.box(0.030, 0.006, 0.034, slab, x + 0.020, -0.001, z + 0.014, turn=turn + 0.5)
    m.bar((-0.010, 0.0, 0.012), (0.012, 0.044, 0.026), 0.0016, IRON, sides=3)


DEEP = 0.80      # how far piers go down: the deck may join high banks


def deck(m, half, paint, thick=0.016, length=0.70): m.box(length, thick, half * 2, paint, 0, -thick, 0, bottom=True)


@work("bridge")
def timber_bridge(m):
    """Piles with cross-beams, planks, a rail on each side"""
    deck(m, 0.084, WOOD.shade(0.9), 0.010)
    for x in (-0.335, 0.335): m.box(0.030, DEEP, 0.176, STONE.shade(0.86).on("rubble"), x, -DEEP - 0.008, 0)
    for x in (-0.15, -0.05, 0.05, 0.15):
        for s in (-1, 1): m.bar((x, -DEEP, s * 0.080), (x, -0.004, s * 0.074), 0.0060, OLD_WOOD, sides=5)
        m.bar((x, -0.014, -0.088), (x, -0.014, 0.088), 0.0050, OLD_WOOD, sides=4)
    for s in (-1, 1):
        for i in range(8): m.box(0.006, 0.030, 0.006, TIMBER.shade(1.3), -0.315 + i * 0.09, -0.004, s * 0.082)
        for y in (0.014, 0.025): m.box(0.66, 0.004, 0.004, TIMBER.shade(1.3), 0, y, s * 0.082)


def spans(m, half, paint, piers, spring, crown):
    """Side walls with an arch between each two piers, and their undersides"""
    w = 0.012
    n = 8 if m.fine else 4
    for a, b in zip(piers, piers[1:]):
        a, b = a + w, b - w
        def y(t): return spring + (crown - spring) * math.sin(math.pi * t)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            x0, x1 = a + (b - a) * t0, a + (b - a) * t1
            for s in (-1, 1):
                q = [(x0, y(t0), s * half), (x1, y(t1), s * half), (x1, 0.0, s * half), (x0, 0.0, s * half)]
                m.sheet(*(q if s > 0 else (q[1], q[0], q[3], q[2])), paint)
            m.sheet((x0, y(t0), half), (x0, y(t0), -half), (x1, y(t1), -half), (x1, y(t1), half), paint.shade(0.6))
    for x in piers: m.box(w * 2, DEEP, half * 2 + 0.010, paint.shade(0.92), x, -DEEP, 0)


@work("bridge@2")
def stone_bridge(m):
    """Three arches with cutwaters, parapets"""
    stone = STONE.shade(1.12)
    piers = (-0.26, -0.09, 0.09, 0.26)
    spans(m, 0.090, stone, piers, -0.085, -0.016)
    m.box(0.70, 0.006, 0.180, stone, 0, -0.006, 0)
    for s in (-1, 1):
        m.box(0.09, DEEP, 0.180, stone, s * 0.305, -DEEP, 0)
        m.box(0.70, 0.022, 0.012, stone.shade(1.04), 0, 0, s * 0.090)
        for x in (-0.09, 0.09): m.lathe([(0.018, -DEEP), (0.018, -0.034), (0, -0.016)], 6, stone.shade(0.9), x, 0, s * 0.094)
        for x in (-0.345, 0.345): m.box(0.018, 0.034, 0.018, stone.shade(1.08), x, -0.004, s * 0.090)


@work("bridge@5")
def concrete_bridge(m):
    """A flat girder on two piers, steel railings"""
    concrete = Paint("plaster", (0.80, 0.79, 0.77))
    deck(m, 0.092, concrete, 0.012)
    m.box(0.70, 0.014, 0.130, concrete.shade(0.8), 0, -0.026, 0, bottom=True)
    for x in (-0.12, 0.12): m.box(0.022, DEEP, 0.120, concrete.shade(0.9), x, -DEEP - 0.02, 0)
    for x in (-0.335, 0.335): m.box(0.030, DEEP, 0.176, concrete.shade(0.92), x, -DEEP - 0.010, 0)
    for s in (-1, 1):
        m.box(0.70, 0.006, 0.010, concrete.shade(1.1), 0, 0, s * 0.087)
        m.box(0.70, 0.003, 0.003, STEEL, 0, 0.022, s * 0.087)
        for i in range(11): m.box(0.003, 0.018, 0.003, STEEL, -0.34 + i * 0.068, 0.006, s * 0.087)


def track(m):
    """On a bridge the rails belong to it. As wide as those of the texture "rails" """
    for i in range(28 if m.fine else 10): m.box(0.010, 0.004, 0.096, TIMBER, -0.3325 + i * (0.02463 if m.fine else 0.0739), 0, 0)
    for s in (-1, 1): m.box(0.70, 0.009, 0.0040, STEEL, 0, 0, s * 0.0270)


@work("railbridge")
def truss(m):
    """Iron lattice girders on stone piers, open above"""
    iron = Paint("metal", (0.36, 0.40, 0.42))
    half = 0.052
    m.box(0.70, 0.010, half * 2, iron.shade(0.8), 0, -0.010, 0, bottom=True)
    track(m)
    for x in (-0.31, 0.31): m.box(0.080, DEEP, half * 2 + 0.030, STONE, x, -DEEP - 0.010, 0)
    for s in (-1, 1):
        z = s * half
        m.bar((-0.29, 0.066, z), (0.29, 0.066, z), 0.0042, iron, sides=4)
        m.bar((-0.345, -0.004, z), (0.345, -0.004, z), 0.0048, iron, sides=4)
        for e in (-1, 1): m.bar((e * 0.345, -0.002, z), (e * 0.29, 0.066, z), 0.0042, iron, sides=4)
        n = 6
        for i in range(n + 1):
            x = -0.29 + 0.58 * i / n
            m.bar((x, 0, z), (x, 0.066, z), 0.0026, iron, sides=4)
            if i < n:
                a, b = (x, x + 0.58 / n) if i < n / 2 else (x + 0.58 / n, x)
                m.bar((a, 0.066, z), (b, 0.0, z), 0.0024, iron, sides=4)


@work("railbridge@6")
def rail_girder(m):
    """Low steel plate girders on concrete"""
    concrete = Paint("plaster", (0.80, 0.79, 0.77))
    steel = Paint("metal", (0.34, 0.48, 0.50))
    m.box(0.70, 0.010, 0.110, BALLAST, 0, -0.010, 0, bottom=True)
    track(m)
    for x in (-0.31, 0.0, 0.31): m.box(0.030 if x == 0 else 0.080, DEEP, 0.100 if x == 0 else 0.124, concrete, x, -DEEP - 0.020, 0)
    for s in (-1, 1):
        m.box(0.70, 0.036, 0.006, steel, 0, -0.022, s * 0.054, bottom=True)
        for i in range(12): m.box(0.004, 0.034, 0.009, steel.shade(0.85), -0.33 + i * 0.06, -0.021, s * 0.054)


# --- in the water ---

@work("net")
def net(m):
    """A ring of floats that holds up a net"""
    n = 14 if m.fine else 7
    for i in range(n):
        a = i * 2 * math.pi / n
        m.lathe([(0.0055, -0.002), (0.0050, 0.005), (0, 0.007)], 5, (WHITE if i % 3 else RED), math.cos(a) * 0.075, 0, math.sin(a) * 0.055)
    if m.fine:
        for i in range(n):
            a, b = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n
            m.bar((math.cos(a) * 0.075, 0.002, math.sin(a) * 0.055), (math.cos(b) * 0.075, 0.002, math.sin(b) * 0.055), 0.0012, WATTLE, sides=3)


# --- building sites ---

@work("stakes")
def stakes(m):
    """Marked out: four pegs with a cord around them, 0.2 by 0.16"""
    c = [(-0.100, -0.080), (0.100, -0.080), (0.100, 0.080), (-0.100, 0.080)]
    for x, z in c: m.bar((x, -0.02, z), (x, 0.032, z), 0.0030, WOOD.shade(1.25), 0.0022, 4)
    for (x0, z0), (x1, z1) in zip(c, c[1:] + c[:1]): m.bar((x0, 0.024, z0), (x1, 0.024, z1), 0.0014, WHITE, sides=3)


@work("material")
def material(m):
    """What a site is supplied with: squared timber, stone, a heap of earth with a shovel in it"""
    for i in range(6): m.box(0.090, 0.009, 0.009, WOOD.shade(1.1 + 0.06 * (i % 2)), -0.046, 0.010 * (i // 3), -0.012 + 0.012 * (i % 3), foot=0)
    for i in range(5): m.box(0.018, 0.012, 0.014, Paint("ashlar", (0.86, 0.80, 0.70)).shade(1 + 0.05 * (i % 2)), 0.030 + 0.020 * (i % 3), 0.013 * (i // 3), -0.026, foot=0)
    heap(m, 0.052, 0.024, 0.034, 0.024, Paint("dirt", (0.66, 0.52, 0.40)))
    m.bar((0.046, 0.016, 0.024), (0.038, 0.050, 0.030), 0.0014, TIMBER, sides=3)


@work("material@5")
def material_modern(m):
    for i in range(3): m.box(0.034, 0.018, 0.026, BRICK, -0.066 + 0.038 * i, 0, -0.022, foot=0)
    for i in range(5): m.bar((-0.080, 0.004 + 0.004 * (i // 3), 0.010 + 0.007 * (i % 3)), (0.010, 0.004 + 0.004 * (i // 3), 0.010 + 0.007 * (i % 3)), 0.0020, STEEL.shade(0.8), sides=4)
    heap(m, 0.060, 0.020, 0.036, 0.024, Paint("dirt", (0.88, 0.78, 0.60)))


@work("scaffold")
def scaffold(m):
    """Poles, ledgers and boards around a box of 1/10 by 1/10 by 1/10; stretched to what is being built"""
    a, h = 0.050, 0.100
    pole = WOOD.shade(1.2)
    for z in (-a, a):
        for x in (-a, 0, a): m.bar((x, -0.02, z), (x, h * 1.12, z), 0.0016, pole, sides=3)
        for y in (0.036, 0.072, 0.104): m.bar((-a * 1.1, y, z), (a * 1.1, y, z), 0.0014, pole, sides=3)
        if m.fine: m.bar((-a, 0.002, z), (0, 0.072, z), 0.0012, pole, sides=3)
    for x in (-a, a):
        for y in (0.036, 0.072, 0.104): m.bar((x, y, -a), (x, y, a), 0.0014, pole, sides=3)
    for y in (0.037, 0.073): m.box(0.100, 0.0016, 0.007, OLD_WOOD, 0, y, a - 0.003, bottom=True)
    m.bar((a * 0.5, -0.01, a * 1.5), (a * 0.62, 0.074, a * 1.02), 0.0016, WOOD, sides=3)


@work("hoist")
def hoist(m):
    """Shear legs with a stone on the rope"""
    for s in (-1, 1): m.bar((0.024 * s, -0.02, 0), (0.0, 0.110, 0.018), 0.0030, WOOD, 0.0024, 4)
    m.bar((0.0, 0.110, 0.018), (0, -0.01, -0.070), 0.0010, DARK, sides=3)
    m.bar((0.0, 0.110, 0.018), (0, 0.052, 0.020), 0.0009, DARK, sides=3)
    m.box(0.018, 0.012, 0.014, Paint("ashlar", (0.88, 0.82, 0.70)), 0, 0.040, 0.020, bottom=True)


@work("hoist@5")
def crane(m):
    """Lattice mast and jib in yellow"""
    y = Paint("metal", (0.96, 0.74, 0.16))
    m.box(0.030, 0.006, 0.030, Paint("concrete", (0.8, 0.8, 0.8)), 0, 0, 0, foot=FOOT)
    for a in (-1, 1):
        for b in (-1, 1): m.bar((a * 0.006, 0, b * 0.006), (a * 0.006, 0.190, b * 0.006), 0.0013, y, sides=3)
    if m.fine:
        for i in range(8): m.bar((-0.006, i * 0.024, 0.006), (0.006, (i + 1) * 0.024, 0.006), 0.0010, y, sides=3)
    m.box(0.014, 0.012, 0.013, y.shade(0.9), 0, 0.182, 0, bottom=True)
    m.bar((-0.044, 0.196, 0), (0.120, 0.196, 0), 0.0034, y, 0.0022, 4)
    m.box(0.016, 0.012, 0.010, Paint("concrete", (0.7, 0.7, 0.7)), -0.040, 0.184, 0, bottom=True)
    m.bar((0.0, 0.214, 0), (0.090, 0.198, 0), 0.0008, DARK, sides=3)
    m.bar((0.084, 0.194, 0), (0.084, 0.090, 0), 0.0008, DARK, sides=3)
    m.box(0.022, 0.005, 0.012, STEEL, 0.084, 0.085, 0, bottom=True)


@work("roadend")
def road_end(m):
    """Where a road stops, beside the place where carts turn at z > 0: a hitching rail, a milestone, a trough"""
    wood = Paint("planks", (0.56, 0.42, 0.30))
    for x in (-0.060, -0.020, 0.020): m.box(0.007, 0.034, 0.007, wood, x, 0, 0, foot=FOOT)
    m.box(0.096, 0.006, 0.005, wood.shade(1.1), -0.020, 0.026, 0, bottom=True)
    m.box(0.096, 0.005, 0.004, wood, -0.020, 0.014, 0, bottom=True)
    m.box(0.017, 0.036, 0.012, Paint("rubble", (0.98, 0.95, 0.88)), 0.052, 0, 0.004, foot=FOOT)
    m.box(0.036, 0.011, 0.015, wood.shade(0.8), -0.022, 0, 0.018, foot=FOOT, top=Paint("pool", (0.7, 0.85, 0.9)))


@work("roadend@5")
def road_end_modern(m):
    """A guard rail with red and white boards, a lamp, a sign"""
    for x in (-0.066, -0.022, 0.022, 0.066): m.box(0.005, 0.024, 0.005, IRON, x, 0, 0, foot=FOOT)
    for i in range(8): m.box(0.0175, 0.012, 0.005, SIGNAL if i % 2 else WHITE, -0.0612 + i * 0.0175, 0.014, 0.003, bottom=True)
    m.bar((0.090, 0, 0.002), (0.090, 0.118, 0.002), 0.0022, IRON, sides=5)
    m.bar((0.090, 0.116, 0.002), (0.084, 0.121, 0.034), 0.0018, IRON, sides=4)
    m.box(0.008, 0.004, 0.018, WHITE, 0.084, 0.118, 0.036, bottom=True)
    m.bar((-0.090, 0, 0), (-0.090, 0.058, 0), 0.0018, IRON, sides=4)
    m.box(0.032, 0.020, 0.003, Paint("metal", (0.16, 0.30, 0.62)), -0.090, 0.050, 0.002, bottom=True)
