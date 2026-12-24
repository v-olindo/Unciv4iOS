"""Merchant ships on their way between two harbours, bow towards +x. Same rules as trades.py."""
import math
from cultures import WHITE
from houses import DARK, TIMBER
from mesh import Paint
from trades import hull, sail
from wonders import STEEL
from works import WOOD, work

OAK = Paint("planks", (0.62, 0.45, 0.31))
CLOTH = Paint("cloth", (0.98, 0.94, 0.84))


def pole(m, x, h, r=0.0022, lean=0.0): m.bar((x, 0, 0), (x + lean, h, 0), r, TIMBER, r * 0.6, 4)


def square(m, x, low, high, w0, w1, belly=0.010, paint=CLOTH):
    """Square sail on its yard, filled by a wind from behind"""
    steps = 3 if m.fine else 1
    for i in range(steps):
        a, b = i / steps, (i + 1) / steps
        out = lambda t: x + 0.003 + belly * math.sin(math.pi * min(1.0, t * 0.9 + 0.1))
        w = lambda t: w0 + (w1 - w0) * t
        y = lambda t: low + (high - low) * t
        sail(m, (out(a), y(a), w(a)), (out(a), y(a), -w(a)), (out(b), y(b), -w(b)), (out(b), y(b), w(b)), paint)
    m.bar((x + 0.002, high, -w1 - 0.004), (x + 0.002, high, w1 + 0.004), 0.0014, TIMBER, sides=3)


def ensign(m, x, y, h, size, aft=False):
    """Flag of whoever sends the ship. It flies with the wind that fills the sails, and behind those that make their own."""
    with m.at(x, 0, y, math.pi if aft else 0): m.flag(0, 0, 0, h, size)


@work("trader")
def galley(m):
    """Low hull, a ram and a curled stern, one large sail, a row of oars on each side"""
    hull(m, 0.190, 0.036, 0.020, Paint("planks", (0.70, 0.50, 0.34)), sheer=0.55, stern=0.35)
    m.bar((0.086, 0.006, 0), (0.112, 0.004, 0), 0.0034, OAK, 0.0010, 4)
    m.bar((-0.090, 0.028, 0), (-0.100, 0.056, 0), 0.0030, OAK, 0.0020, 4); m.bar((-0.100, 0.056, 0), (-0.086, 0.064, 0), 0.0020, OAK, sides=4)
    pole(m, 0.010, 0.104)
    square(m, 0.010, 0.040, 0.094, 0.040, 0.044, 0.012, Paint("cloth", (0.98, 0.86, 0.66)))
    for i in range(8 if m.fine else 4):
        x = -0.062 + i * (0.016 if m.fine else 0.034)
        for s in (-1, 1): m.bar((x, 0.018, s * 0.014), (x - 0.014, -0.003, s * 0.046), 0.0011, WOOD, sides=3)
    ensign(m, 0.010, 0.100, 0.043, 0.062)
    for x in (-0.050, -0.066): m.box(0.012, 0.012, 0.014, Paint("cloth", (0.80, 0.40, 0.28)), x, 0.018, 0)


@work("trader@2")
def cog(m):
    """High straight sides, castles fore and aft with battlements, a rudder at the stern, one square sail"""
    hull(m, 0.150, 0.052, 0.036, OAK, sheer=0.45, stern=0.7)
    for x, w, h in ((-0.056, 0.036, 0.018), (0.050, 0.026, 0.014)):
        m.box(w, h, 0.040, Paint("planks", (0.72, 0.54, 0.38)), x, 0.040, 0, bottom=True)
        if m.fine:
            for s in (-1, 1):
                for k in range(3): m.box(0.006, 0.006, 0.004, OAK, x - w / 2 + 0.006 + k * (w - 0.012) / 2, 0.040 + h, s * 0.018)
    pole(m, 0.002, 0.150, 0.0028)
    square(m, 0.002, 0.056, 0.128, 0.044, 0.044, 0.016)
    m.box(0.014, 0.010, 0.014, WOOD, 0.003, 0.136, 0, bottom=True)
    m.bar((0.060, 0.050, 0), (0.092, 0.066, 0), 0.0016, TIMBER, sides=3)
    ensign(m, 0.002, 0.144, 0.048, 0.067)


@work("NearEast/trader@1", "Egypt/trader@1", "SubSaharan/trader@1", "SouthAsia/trader@1", "NearEast/trader@2", "Egypt/trader@2", "SubSaharan/trader@2", "SouthAsia/trader@2",
      "NearEast/trader@3", "Egypt/trader@3", "SubSaharan/trader@3", "SouthAsia/trader@3")
def dhow(m):
    """Raking bow, square stern, two lateen sails on long yards"""
    hull(m, 0.180, 0.044, 0.024, Paint("planks", (0.76, 0.58, 0.40)), sheer=0.75, stern=0.7)
    m.box(0.036, 0.014, 0.034, Paint("planks", (0.66, 0.46, 0.32)), -0.066, 0.034, 0)
    ensign(m, -0.084, 0.044, 0.062, 0.062, aft=True)
    for x, h, k in ((0.026, 0.110, 1.0), (-0.044, 0.080, 0.70)):
        pole(m, x, h, 0.0024, 0.008)
        m.bar((x + 0.066 * k, 0.034, 0.003), (x - 0.050 * k, h + 0.052 * k, 0.003), 0.0016, TIMBER, sides=3)
        sail(m, (x + 0.064 * k, 0.038, 0.004), (x - 0.048 * k, h + 0.048 * k, 0.004), (x - 0.056 * k, 0.040, 0.016), (x - 0.056 * k, 0.040, 0.016))


@work("EastAsia/trader@1", "EastAsia/trader@2", "EastAsia/trader@3")
def ocean_junk(m):
    """Flat bow, high stern, three sails of matting with battens"""
    hull(m, 0.190, 0.054, 0.030, Paint("planks", (0.56, 0.38, 0.28)), sheer=0.62, stern=0.95)
    m.box(0.046, 0.018, 0.044, Paint("planks", (0.74, 0.34, 0.24)), -0.066, 0.040, 0)
    mat = Paint("wattle", (0.98, 0.62, 0.42))
    ensign(m, 0.004, 0.148, 0.043, 0.064)
    for x, h, w in ((0.004, 0.152, 0.036), (0.062, 0.106, 0.026), (-0.058, 0.112, 0.026)):
        pole(m, x, h, 0.0026)
        n = 5 if m.fine else 1
        low = 0.046 if x < 0.03 else 0.040
        for i in range(n):
            a, b = i / n, (i + 1) / n
            y = lambda t: low + (h - low - 0.006) * t
            lead, trail = 0.30 * w, lambda t: w * (1.28 - 0.25 * t * t)
            sail(m, (x + lead, y(a), 0.004), (x - trail(a), y(a), 0.010), (x - trail(b), y(b), 0.010), (x + lead, y(b), 0.004), mat.shade(1.0 - 0.06 * (i % 2)))
            if m.fine: m.bar((x + lead, y(b), 0.004), (x - trail(b), y(b), 0.010), 0.0010, TIMBER, sides=3)


@work("trader@3")
def fluyt(m):
    """Round and roomy, narrow above, three masts"""
    hull(m, 0.180, 0.054, 0.036, Paint("planks", (0.52, 0.36, 0.25)), sheer=0.55, stern=0.80)
    m.box(0.034, 0.024, 0.032, OAK, -0.070, 0.044, 0)
    m.bar((0.080, 0.050, 0), (0.122, 0.074, 0), 0.0018, TIMBER, sides=3)
    for x, h, w in ((0.004, 0.166, 0.040), (0.052, 0.142, 0.034)):
        pole(m, x, h, 0.0026)
        square(m, x, 0.056, 0.056 + (h - 0.06) * 0.50, w, w * 0.92, 0.012)
        square(m, x, 0.060 + (h - 0.06) * 0.52, h - 0.010, w * 0.82, w * 0.62, 0.010)
    pole(m, -0.054, 0.116)
    sail(m, (-0.038, 0.062, 0.002), (-0.094, 0.070, 0.006), (-0.070, 0.118, 0.004), (-0.070, 0.118, 0.004))
    ensign(m, 0.004, 0.162, 0.043, 0.064)


@work("trader@4")
def clipper(m):
    """Long black hull with a sharp bow, three tall masts full of sail"""
    hull(m, 0.240, 0.042, 0.028, Paint("metal", (0.13, 0.14, 0.17)), sheer=0.35, stern=0.55, deck=Paint("planks", (0.90, 0.72, 0.50)))
    m.box(0.030, 0.008, 0.018, WHITE, -0.030, 0.026, 0)
    m.bar((0.110, 0.034, 0), (0.158, 0.052, 0), 0.0018, TIMBER, sides=3)
    rows = 4 if m.fine else 2
    for x, h, w in ((0.056, 0.168, 0.040), (0.000, 0.184, 0.044), (-0.058, 0.156, 0.036)):
        pole(m, x, h, 0.0024)
        for i in range(rows):
            a, b = i / rows, (i + 0.90) / rows
            square(m, x, 0.040 + (h - 0.046) * a, 0.040 + (h - 0.046) * b, w * (1 - 0.52 * a), w * (1 - 0.52 * b), 0.008)
    for k in (0.0, 0.020): sail(m, (0.150 - k, 0.050 - k * 0.3, 0), (0.086 - k, 0.050, 0.004), (0.062, 0.144 - k * 2, 0), (0.062, 0.144 - k * 2, 0))
    ensign(m, 0.000, 0.180, 0.043, 0.064)
    sail(m, (-0.062, 0.042, 0.002), (-0.112, 0.044, 0.006), (-0.098, 0.096, 0.004), (-0.062, 0.084, 0.002))


@work("trader@5")
def tramp_steamer(m):
    """Freighter of the thirties: holds with derricks fore and aft, white house in the middle, a tall funnel with a ring"""
    hull(m, 0.250, 0.050, 0.034, Paint("metal", (0.17, 0.18, 0.21)), sheer=0.35, stern=0.72, deck=Paint("planks", (0.74, 0.60, 0.44)))
    hull(m, 0.252, 0.0525, 0.010, Paint("metal", (0.62, 0.20, 0.16)), sheer=0.0, stern=0.72)
    m.box(0.058, 0.018, 0.038, WHITE, -0.006, 0.030, 0); m.box(0.024, 0.014, 0.034, Paint("ribbon", (1.0, 1.0, 1.0)), 0.010, 0.048, 0, top=WHITE)
    m.lathe([(0.0098, 0.046), (0.0092, 0.096), (0, 0.096)], 10, Paint("metal", (0.80, 0.26, 0.18)), -0.018)
    m.lathe([(0.0101, 0.084), (0.0100, 0.0965), (0, 0.0965)], 10, DARK, -0.018)
    for x in (0.064, -0.070):
        m.bar((x, 0.030, 0), (x, 0.108, 0), 0.0024, STEEL, 0.0016, 4)
        for d in (-1, 1): m.bar((x, 0.042, 0), (x + d * 0.032, 0.082, d * 0.010), 0.0014, STEEL, sides=3)
        for d in (-0.022, 0.022): m.box(0.026, 0.006, 0.022, Paint("cloth", (0.50, 0.46, 0.34)), x + d, 0.030, 0)
    for s in (-1, 1): m.box(0.014, 0.005, 0.006, WHITE, -0.024, 0.050, s * 0.018)
    ensign(m, -0.112, 0.034, 0.070, 0.067, aft=True)


@work("trader@6")
def container_carrier(m):
    """Long hull, boxes stacked in many colours, bridge aft"""
    hull(m, 0.300, 0.054, 0.034, Paint("metal", (0.14, 0.34, 0.54)), sheer=0.22, stern=0.95, deck=Paint("metal", (0.46, 0.30, 0.24)))
    hull(m, 0.302, 0.0565, 0.010, Paint("metal", (0.66, 0.20, 0.16)), sheer=0.0, stern=0.95)
    m.box(0.022, 0.056, 0.048, WHITE, -0.104, 0.030, 0); m.box(0.0226, 0.009, 0.0486, Paint("curtain", (0.5, 0.7, 0.9)), -0.104, 0.072, 0); m.box(0.014, 0.006, 0.060, WHITE, -0.102, 0.086, 0)
    m.lathe([(0.0080, 0.03), (0.0080, 0.084), (0, 0.084)], 8, Paint("metal", (0.14, 0.34, 0.54)), -0.128)
    colours = ((0.80, 0.28, 0.20), (0.22, 0.44, 0.66), (0.90, 0.66, 0.22), (0.30, 0.56, 0.40), (0.86, 0.86, 0.84), (0.76, 0.44, 0.22))
    rows = 3 if m.fine else 1
    for i in range(7):
        x = -0.076 + i * 0.026
        for k in range(rows):
            h = 0.012 * (2 + (i * 2 + k * 3) % 3 - (1 if i == 6 else 0))
            w = 0.048 if i < 6 else 0.036
            m.box(0.0240, h, w / rows - 0.0008, Paint("corrugated", colours[(i * 3 + k * 2) % 6]), x, 0.030, (k - (rows - 1) / 2) * w / rows)
    ensign(m, -0.140, 0.034, 0.075, 0.073, aft=True)
