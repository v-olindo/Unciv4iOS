"""What moves about on worked land, and what stands around while something is being built. See docs/ios-port/3D-improvements.md, "Life on the land".

Whatever moves looks along x and stands on y = 0; Kotlin carries it along its way (Walker) or turns it (Mover, names in "part-").
"""
import math
from cultures import BRICK, WHITE
from houses import DARK, TIMBER
from land import BAY, IRON, OX, RED, WATTLE, beast, man, tyre
from mesh import Paint, FOOT
from wonders import STEEL
from works import HAY, OLD_WOOD, WOOD, heap, wheel, work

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
