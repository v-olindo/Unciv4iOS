"""The natural wonders. x goes east, y up, z south, towards the player; the corner of the hexagon is at 1. What each is modelled after: docs/ios-port/Natural-wonders.md."""
import numpy as np
from scipy import ndimage

from sculpt import (Solid, cells, colour, erode, fractal, grid, look_up, mix, noise, paint, ridged, settle, smooth)

# Plants and stones, numbered as in Landmarks.kt
PINE, COLD_PINE, ASPEN, GOLDEN_ASPEN, OAK, JUNGLE, BUSH, DESERT_OAK, SPINIFEX, PALM, CHERRY, BOULDER, REED, MEADOW, SHRINE, MINE, MONASTERY, HOUSE, RED_BOULDER, PALE_BOULDER, RAFT, HUT, IDOL, FLOWER = range(24)


def rim(x, z, inner=0.84, outer=1.04, seed=9):
    """1 on the landmark, 0 on the land around it, with a ragged edge between them. Reaches no farther than the hexagon."""
    ax, az = np.abs(x), np.abs(z)
    hexagon = np.maximum(az, ax * 0.8660254 + az * 0.5) / 0.8660254
    return smooth(outer, inner, hexagon + 0.10 * fractal(x * 5, z * 5, 0, seed, 3))


def strew(rng, count, allowed, size, kinds, height, apart=0.02, reach=0.98):
    """Plants where allowed(x, z) is likely, none closer to the next than [apart]"""
    out, spots = [], np.zeros((0, 2))
    x = rng.uniform(-reach, reach, count * 30); z = rng.uniform(-reach, reach, count * 30)
    likely = allowed(x, z) > rng.uniform(0, 1, len(x))
    for px, pz in zip(x[likely], z[likely]):
        if len(out) == count: break
        if len(spots) and (np.hypot(spots[:, 0] - px, spots[:, 1] - pz) < apart).any(): continue
        spots = np.vstack([spots, [px, pz]])
        out.append((int(rng.choice(kinds)), float(px), float(look_up(height, np.array([px]), np.array([pz]))[0]), float(pz), float(rng.uniform(*size))))
    return out


def uluru():
    x, z = grid()
    # The beds stand on end and cross the rock at a slant. All its furrows follow them, over the top and down both sides.
    def along(x, z): return x * 0.94 + z * 0.34 + 0.05 * noise(x * 1.6, z * 1.6, 0, 3)
    def body(x, z):
        """0 at the foot, 1 in the middle"""
        x, z = x * 1.10, z * 1.10 + 0.02
        a = 0.94 + 0.03 * np.sin(2.3 * z + 1); b = 0.54 + 0.09 * x - 0.04 * np.cos(4.0 * x + 0.5)
        return 1 - (np.abs(x / a) ** 2.5 + np.abs((z + 0.03) / b) ** 2.5) ** (1 / 2.5)
    # Coves between broad buttresses, none like the next: where along the beds, how wide, how deep on the southern and on the northern side
    coves = [(-0.665, 0.050, 0.17, 0.05), (-0.42, 0.075, 0.30, 0.03), (-0.315, 0.026, 0.12, 0.17), (-0.05, 0.030, 0.11, 0.05), (0.075, 0.085, 0.34, 0.06), (0.21, 0.030, 0.07, 0.22), (0.415, 0.040, 0.21, 0.04), (0.52, 0.060, 0.10, 0.18), (0.70, 0.050, 0.055, 0.04)]
    def cove(x, z):
        s = along(x, z) * 1.10 + 0.020 * noise(x * 3, z * 3, 0, 4); south = smooth(-0.05, 0.12, z)
        out = 0
        for (at, wide, front, back) in coves:
            deep = back + (front - back) * south
            # Hollows as water makes them: narrow at the bottom, wide open between round shoulders
            out = np.maximum(out, deep * np.exp(-(np.abs(s - at) / wide) ** 1.25))
        return out
    inner = body(x, z)
    t = inner - cove(x, z) * smooth(0.62, 0.06, inner) + 0.020 * fractal(x * 5, z * 5, 0, 5, 3)
    rise = np.clip(t / 0.50, 0, 1)
    h = 0.92 * (1 - (1 - rise) ** 2.7) ** 0.80 + 0.08 * smooth(0, 0.03, rise)
    top = 0.325 - 0.045 * smooth(0.15, -0.85, x) + 0.022 * noise(x * 2.0, z * 2.0, 0, 7)
    # The furrows on the plateau: many, shallow, and never even
    s = along(x, z)
    furrow = 0.0065 * np.sin(s * 96 + 5 * noise(x * 1.7, z * 1.7, 0, 8)) * smooth(-0.3, 0.4, noise(x * 3, z * 3, 0, 10)) + 0.016 * noise(s * 9, z * 1.2, 0, 6) + 0.007 * noise(s * 26, z * 2.5, 0, 11)
    height = h * (top + furrow * smooth(0.15, 0.7, rise))
    height = np.maximum(height, 0.005 * (1 + noise(x * 6, z * 6, 0, 2)))

    def carve(x, y, z):
        s = along(x, z)
        steep = smooth(0.42, 0.05, body(x, z)) * smooth(0.015, 0.05, y)
        ribs = 0.0050 * np.sin(s * 118 + 5 * noise(x * 3, y * 2, z * 3, 12)) + 0.0042 * noise(s * 34, y * 2.5, z * 2, 13)
        # Hollows that look like the inside of a honeycomb, in patches; and shells that have come off
        patch = smooth(0.10, 0.28, noise(x * 3.3, y * 4, z * 3.3, 21)) * smooth(0.05, 0.11, y) * smooth(0.36, 0.26, y)
        near, second, _ = cells(x * 21, y * 30, z * 21, 22)
        comb = 0.024 * patch * smooth(0.55, 0.20, near)
        # Caves along the foot, like waves about to break
        mouth = smooth(0.10, 0.30, noise(x * 7.5, 0, z * 7.5, 23)) * np.exp(-((y - 0.036) / 0.016) ** 2)
        return (ribs * smooth(0.02, 0.06, y) + comb + 0.026 * mouth) * steep + 0.0025 * noise(s * 60, y * 8, z * 8, 14) * smooth(0.02, 0.05, y)

    ground = np.zeros_like(height) + smooth(0.016, 0.035, height)

    def surface(p, n):
        x, y, z = p.T
        s = along(x, z)
        rock = np.maximum(look_up(ground, x, z), smooth(0.018, 0.034, y))
        c = colour(x, (0.640, 0.365, 0.255))
        # Beds a little redder and paler by turns
        c = paint(c, (0.735, 0.470, 0.345), 0.45 * smooth(-0.1, 0.6, noise(s * 46, y * 1.2, z * 1.2, 31)))
        c = paint(c, (0.515, 0.265, 0.185), 0.50 * smooth(0.0, 0.6, noise(s * 29, y * 1.5, z * 1.5, 32)))
        # Weathered to rust where rain hardly gets, greyer where the rock is fresh
        c = paint(c, (0.62, 0.42, 0.33), 0.35 * smooth(-0.1, 0.5, fractal(x * 4, y * 5, z * 4, 33, 3)))
        # Black with algae where water comes down after rain
        run = smooth(0.05, 0.16, look_up(cove_map, x, z)) * smooth(0.95, 0.6, n[:, 1])
        c = paint(c, (0.30, 0.17, 0.14), 0.62 * run * smooth(-0.35, 0.35, noise(s * 60, y * 2, z * 2, 34)))
        # Red sand, and the scrub that lives on the water that runs off
        sand = paint(colour(x, (0.690, 0.430, 0.290)), (0.755, 0.530, 0.375), smooth(-0.2, 0.6, fractal(x * 6, z * 6, 0, 35, 3)))
        green = smooth(0.0, 0.28, fractal(x * 7, z * 7, 0, 36, 3) + 0.30 * np.exp(-(np.abs(look_up(edge, x, z) - 0.05) / 0.05) ** 2) - 0.08)
        sand = paint(sand, (0.43, 0.42, 0.25), 0.72 * green)
        kind = mix(mix(0.5, 0.85, green), 0.0, rock)
        return paint(sand, 0, 0) * (1 - rock)[:, None] + c * rock[:, None], kind.astype(np.float32), np.zeros_like(x)

    cove_map = cove(x, z).astype(np.float32)
    # Distance from the foot of the rock
    edge = (ndimage.distance_transform_edt(height < 0.03) * (x[0, 1] - x[0, 0])).astype(np.float32)
    rng = np.random.default_rng(5)
    free = lambda px, pz: smooth(0.012, 0.03, look_up(edge, px, pz)) * rim(px, pz, 0.80, 0.98)
    plants = strew(rng, 34, lambda px, pz: free(px, pz) * smooth(0.22, 0.03, look_up(edge, px, pz)), (0.050, 0.080), [DESERT_OAK], height, 0.050)
    plants += strew(rng, 170, lambda px, pz: free(px, pz) * 0.8, (0.011, 0.018), [BUSH, SPINIFEX, SPINIFEX, SPINIFEX], height, 0.030)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.82, 1.08), smooth(0.03, 0.0, look_up(edge, px, pz))), plants=plants, radius=0.88, look=(-0.50, 0.0), wall=(1.7, 0.45))


def terraces(value, steps, sharp):
    """Turns a slope into cliffs and benches"""
    at = value * steps
    whole = np.floor(at)
    return (whole + smooth(0.5 - sharp, 0.5 + sharp, at - whole)) / steps


def grand_mesa():
    x, z = grid()
    warp = 0.10 * fractal(x * 2.1, z * 2.1, 0, 41, 3)
    # Long from west to east, with bays and headlands where creeks have eaten into it, and a crest along the top
    def inside(x, z, grow=0.0):
        a, b = 0.86 + grow, 0.66 + grow
        return 1 - (np.abs(x / a) ** 2.6 + np.abs(z / b) ** 2.6) ** (1 / 2.6)
    bays = 0.0
    for (bx, bz, reach, deep) in ((-0.44, 0.62, 0.13, 0.42), (0.16, 0.64, 0.17, 0.46), (0.60, 0.44, 0.09, 0.30), (0.88, -0.12, 0.16, 0.34), (-0.86, 0.14, 0.13, 0.32), (0.32, -0.68, 0.18, 0.34), (-0.36, -0.68, 0.15, 0.32), (-0.14, 0.56, 0.06, 0.20)):
        bays = np.maximum(bays, deep * np.exp(-(((x - bx) / reach) ** 2 + ((z - bz) / (reach * 1.5)) ** 2)))
    shape = inside(x, z) - bays + warp * 0.70 + 0.045 * fractal(x * 8, z * 8, 0, 42, 3)
    # From the foot up: shale in badlands, a cliff of sandstone, wooded slopes with slumped benches, talus, and the cap of basalt
    shale = 0.150 * smooth(-0.24, 0.02, shape + 0.02 * ridged(x * 7, z * 7, 0, 44))
    sandstone = 0.075 * smooth(0.020, 0.036, shape + 0.018 * noise(x * 9, z * 9, 0, 43))
    slope = 0.120 * smooth(0.03, 0.21, shape)
    slump = 0.018 * smooth(0.0, 0.5, noise(x * 7, z * 7, 0, 45)) * smooth(0.05, 0.10, shape) * smooth(0.20, 0.15, shape)
    height = shale + sandstone + slope + slump
    height = settle(height, 1.1, 8, where=smooth(0.09, 0.05, shape) * 0.4)
    # Creeks cut the soft beds
    hard = np.clip(smooth(0.17, 0.21, shape) + 0.6 * smooth(0.015, 0.03, shape) * smooth(0.06, 0.04, shape), 0, 0.97)
    height, wet = erode(height, 60000, seed=4, hardness=np.maximum(hard, 0.97 * smooth(0.0, 0.03, shape)), strength=0.16, capacity=4, steps=60)
    wet = ndimage.gaussian_filter(np.log1p(wet), 0.8)
    edge_ = 0.215 + 0.014 * noise(x * 13, z * 13, 0, 46) + 0.012 * noise(x * 30, z * 30, 0, 47)
    cap = smooth(edge_ - 0.007, edge_ + 0.007, shape)
    table = 0.420 + 0.0085 * fractal(x * 4, z * 4, 0, 48, 3)
    # The crest, a narrow wall left between two old valleys of ice
    crest_z = -0.16 + 0.05 * np.sin(x * 5 + 1) + 0.02 * noise(x * 6, 0, 0, 49)
    crest = 0.060 * np.exp(-(np.abs(z - crest_z) / 0.035) ** 1.6) * smooth(-0.05, 0.10, x) * smooth(0.52, 0.36, x)
    # Hollows with lakes in them, where slumping and ice have left the top uneven
    lakes = [(-0.42, 0.10, 0.075, 0.040, 0.4), (-0.20, -0.17, 0.060, 0.034, -0.3), (-0.13, 0.20, 0.090, 0.042, 0.2), (0.12, 0.05, 0.062, 0.038, 0.8), (0.30, 0.17, 0.078, 0.036, -0.4), (0.44, -0.02, 0.046, 0.030, 0.0), (-0.50, -0.14, 0.044, 0.030, 1.0), (0.05, -0.31, 0.055, 0.026, 0.1), (-0.30, 0.27, 0.036, 0.022, 0.6), (0.19, 0.30, 0.032, 0.021, 0.0), (0.33, -0.30, 0.040, 0.024, 0.5), (-0.02, -0.06, 0.030, 0.020, 0.3), (-0.33, -0.04, 0.026, 0.018, 0.2), (0.50, 0.12, 0.024, 0.017, 1.2)]
    lake = np.full(x.shape, 9.0, np.float32)
    for (lx, lz, a, b, turn) in lakes:
        u = (x - lx) * np.cos(turn) + (z - lz) * np.sin(turn); v = (z - lz) * np.cos(turn) - (x - lx) * np.sin(turn)
        lake = np.minimum(lake, np.hypot(u / a, v / b))
    lake = lake + 0.22 * fractal(x * 16, z * 16, 0, 50, 2)
    height = mix(np.minimum(height, 0.345), table + crest, cap)
    height = np.where(lake < 1.35, mix(0.4085, height, smooth(1.0, 1.35, lake)), height)
    # Boulders at the foot of the cap
    apron = smooth(0.09, 0.19, shape) * (1 - cap)
    height = np.maximum(height, 0.004 * (1 + noise(x * 6, z * 6, 0, 51)))
    shape_, cap_, lake_, wet_, apron_ = (np.float32(v) for v in (shape, cap, lake, wet, apron))

    def carve(x, y, z):
        s = look_up(shape_, x, z)
        # Basalt breaks into columns, and each flow has weathered back at its foot
        wall = smooth(0.335, 0.350, y) * smooth(0.418, 0.408, y) * smooth(0.235, 0.215, s)
        near, second, name = cells(x * 27, 0, z * 27, 61)
        columns = 0.016 * (name - 0.5) + 0.014 * smooth(0.16, 0.0, second - near)
        flow = 0.007 * np.sin(y * 210 + 2 * noise(x * 5, 0, z * 5, 62))
        # The cliff of sandstone: beds that stand out and beds that have crumbled
        cliff = smooth(0.120, 0.140, y) * smooth(0.265, 0.235, y) * smooth(0.07, 0.03, np.abs(s - 0.03))
        beds = 0.0055 * np.sin(y * 230 + 5 * noise(x * 4, y * 2, z * 4, 63)) + 0.014 * noise(x * 17, y * 4, z * 17, 64) + 0.006 * noise(x * 40, y * 12, z * 40, 67)
        rubble = 0.004 * look_up(apron_, x, z) * noise(x * 40, y * 40, z * 40, 65)
        return wall * (columns + flow) + cliff * beds * (0.35 + 0.65 * smooth(-0.3, 0.4, noise(x * 8, y * 6, z * 8, 66))) + rubble

    def surface(p, n):
        x, y, z = p.T
        s, inside_cap, water = look_up(shape_, x, z), look_up(cap_, x, z), look_up(lake_, x, z)
        flat = smooth(0.72, 0.93, n[:, 1])
        patch = fractal(x * 5, z * 5, 0, 71, 3)
        fleck = noise(x * 34, y * 34, z * 34, 72)
        # Shale: grey and buff, banded, paler in the washes, with sage on it further out
        c = paint(colour(x, (0.660, 0.575, 0.425)), (0.560, 0.500, 0.395), smooth(-0.3, 0.5, np.sin(y * 150 + 3 * patch) * 0.6 + 0.6 * patch))
        c = paint(c, (0.505, 0.520, 0.325), 0.75 * smooth(-0.1, 0.35, patch + 0.3 * flat - 0.25) * smooth(0.12, 0.06, y))
        kind = mix(0.25, 0.8, smooth(0.0, 0.4, patch) * smooth(0.12, 0.06, y))
        # Sandstone in beds of buff, rust and cream
        beds = smooth(0.105, 0.130, y + 0.012 * patch)
        stone = paint(colour(x, (0.705, 0.555, 0.400)), (0.600, 0.400, 0.290), smooth(0.1, 0.6, np.sin(y * 190 + 2.5 * patch)))
        stone = paint(stone, (0.800, 0.720, 0.580), 0.8 * smooth(0.45, 0.8, np.sin(y * 71 + 2 + 2 * patch)))
        c = paint(c, 0, 0) * (1 - beds)[:, None] + stone * beds[:, None]
        kind = mix(kind, 0.0, beds)
        # Oak brush and grass on the slopes below the cap
        slope = smooth(0.200, 0.235, y + 0.02 * patch) * smooth(0.42, 0.62, n[:, 1])
        brush = paint(colour(x, (0.330, 0.375, 0.205)), (0.500, 0.460, 0.270), smooth(-0.1, 0.5, noise(x * 11, z * 11, 0, 73)))
        c = c * (1 - slope)[:, None] + brush * slope[:, None]
        kind = mix(kind, 1.0, slope)
        # Grey boulder fields under the cliffs
        scree = smooth(0.300, 0.330, y + 0.13 * noise(x * 7, z * 7, 0, 74)) * (1 - inside_cap)
        talus = paint(colour(x, (0.430, 0.410, 0.385)), (0.545, 0.520, 0.480), smooth(-0.2, 0.5, fleck))
        c = c * (1 - scree)[:, None] + talus * scree[:, None]
        kind = mix(kind, 0.0, scree)
        # Basalt, dark, with rust in its joints and pale lichen
        wall = smooth(0.328, 0.342, y) * smooth(0.90, 0.70, n[:, 1])
        near, second, name = cells(x * 27, 0, z * 27, 61)
        basalt = paint(colour(x, (0.315, 0.285, 0.265)), (0.425, 0.385, 0.350), name)
        basalt = paint(basalt, (0.52, 0.48, 0.41), 0.5 * smooth(0.15, 0.5, fleck))
        basalt = paint(basalt, (0.40, 0.27, 0.20), 0.45 * smooth(0.2, 0.5, noise(x * 9, y * 12, z * 9, 75)))
        c = c * (1 - wall)[:, None] + basalt * wall[:, None]
        kind = mix(kind, 0.0, wall)
        # On top golden meadows between the woods
        meadow = smooth(0.396, 0.405, y) * smooth(0.65, 0.85, n[:, 1]) * inside_cap
        grass = paint(colour(x, (0.335, 0.375, 0.195)), (0.600, 0.525, 0.310), smooth(-0.02, 0.35, look_up(open_, x, z)))
        c = c * (1 - meadow)[:, None] + grass * meadow[:, None]
        kind = mix(kind, 1.0, meadow)
        shore = smooth(1.22, 1.08, water)
        c = paint(c, (0.50, 0.44, 0.33), shore * 0.8)
        pool = smooth(1.08, 1.00, water)
        c = paint(c, (0.115, 0.255, 0.345), pool)
        kind = mix(kind, 0.25, pool)
        return c, kind.astype(np.float32), (0.30 * pool).astype(np.float32)

    # Where meadows are, on top
    open_ = np.float32(fractal(x * 4.2, z * 4.2, 0, 77, 3) + 0.25 * smooth(1.9, 1.2, lake) - 0.03)
    rng = np.random.default_rng(8)
    wood = lambda px, pz: smooth(0.90, 1.0, look_up(cap_, px, pz)) * smooth(1.18, 1.30, look_up(lake_, px, pz)) * smooth(0.22, 0.02, look_up(open_, px, pz))
    below = lambda px, pz: smooth(0.050, 0.07, look_up(shape_, px, pz)) * smooth(0.200, 0.17, look_up(shape_, px, pz)) * smooth(-0.35, 0.15, noise(px * 5, pz * 5, 0, 78))
    plants = strew(rng, 430, wood, (0.046, 0.074), [PINE, PINE, COLD_PINE, COLD_PINE], height, 0.0165)
    plants += strew(rng, 60, lambda px, pz: wood(px, pz) * smooth(0.15, 0.4, noise(px * 6, pz * 6, 0, 79)), (0.045, 0.062), [GOLDEN_ASPEN, GOLDEN_ASPEN, ASPEN], height, 0.022)
    plants += strew(rng, 190, below, (0.034, 0.054), [PINE, COLD_PINE, PINE, ASPEN, GOLDEN_ASPEN], height, 0.018)
    plants += strew(rng, 40, lambda px, pz: smooth(-0.16, -0.22, look_up(shape_, px, pz)) * rim(px, pz, 0.8, 0.98), (0.010, 0.016), [BUSH, SPINIFEX], height, 0.04)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.80, 1.05), 0.0 + smooth(0.02, 0.05, look_up(height, px, pz))), plants=plants, radius=0.92, look=(-0.45, 0.0), wall=(1.3, 0.7))


def rounded_square(x, z, half, power, turn):
    c, s = np.cos(turn), np.sin(turn)
    return ((np.abs(x * c + z * s) / half) ** power + (np.abs(z * c - x * s) / half) ** power) ** (1 / power)


def barringer_crater():
    x, z = grid()
    # Joints in the rock have made it more of a square than a circle
    def out(x, z): return rounded_square(x, z, 0.565, 3.1, 0.55) + 0.045 * fractal(x * 3, z * 3, 0, 81, 2)
    def ribs(x, z):
        """Gullies that run straight down the wall, between ribs"""
        turn = np.arctan2(z, x)
        u, v = np.cos(turn), np.sin(turn)
        return 0.65 * ridged(u * 5.5, v * 5.5, 0, 82, 2) + 0.35 * ridged(u * 13, v * 13, np.hypot(x, z) * 2, 83, 2)
    r = out(x, z)
    top = 0.150 + 0.022 * noise(x * 3.5, z * 3.5, 0, 84) + 0.012 * noise(x * 11, z * 11, 0, 85)
    # Under the edge a cliff, below it rubble, ever flatter, and a level floor
    wall = smooth(0.93, 1.0, r) * 0.30 + 0.70 * np.clip((r - 0.40) / 0.555, 0, 1) ** 1.75
    inner = 0.012 + (top - 0.012) * wall - 0.050 * (1 - ribs(x, z)) * smooth(0.46, 0.75, r) * smooth(0.99, 0.90, r)
    inner = inner + 0.004 * fractal(x * 14, z * 14, 0, 86, 2)
    # What was thrown out lies around it in hummocks
    outer = top * np.clip(r, 1, 9) ** -5.2 + 0.020 * smooth(1.0, 1.12, r) * smooth(1.75, 1.2, r) * fractal(x * 11, z * 11, 0, 87, 3)
    height = np.where(r < 1, np.maximum(inner, 0.008), np.maximum(outer, 0.004))
    height = ndimage.gaussian_filter(height, 0.8)
    r_ = np.float32(r)

    def carve(x, y, z):
        r = look_up(r_, x, z)
        cliff = smooth(0.90, 0.94, r) * smooth(1.01, 0.985, r) * smooth(0.075, 0.095, y)
        beds = 0.007 * np.sin(y * 330 + 3 * noise(x * 5, 0, z * 5, 88)) + 0.013 * noise(x * 26, y * 6, z * 26, 89)
        blocks = 0.006 * smooth(1.0, 1.03, r) * smooth(1.35, 1.05, r) * noise(x * 42, y * 42, z * 42, 90)
        return cliff * beds + blocks

    def surface(p, n):
        x, y, z = p.T
        r = look_up(r_, x, z)
        patch = fractal(x * 5, z * 5, 0, 91, 3)
        fine = noise(x * 30, y * 30, z * 30, 92)
        rib = ribs(x, z)
        # Rubble: buff on the ribs, greyer in the gullies
        c = paint(colour(x, (0.545, 0.485, 0.400)), (0.720, 0.640, 0.505), smooth(0.45, 0.85, rib) * 0.9)
        c = paint(c, (0.560, 0.370, 0.265), 0.45 * smooth(0.0, 0.45, noise(x * 4, z * 4, 0, 93)) * smooth(0.62, 0.80, r))
        # The floor, with the pale bed of a lake that was there once, and the old shaft in its middle
        floor = smooth(0.52, 0.38, r)
        c = paint(c, (0.620, 0.560, 0.450), floor)
        c = paint(c, (0.560, 0.520, 0.375), 0.6 * floor * smooth(0.0, 0.4, patch))
        c = paint(c, (0.850, 0.820, 0.740), smooth(0.13, 0.05, np.hypot(x - 0.02, z) + 0.05 * patch))
        # Red Moenkopi over yellow Kaibab in the cliff
        cliff = smooth(0.89, 0.93, r) * smooth(1.015, 0.99, r) * smooth(0.90, 0.70, n[:, 1])
        beds = paint(colour(x, (0.640, 0.530, 0.390)), (0.425, 0.330, 0.260), smooth(0.0, 0.5, np.sin(y * 330 + 3 * noise(x * 5, 0, z * 5, 88))))
        beds = paint(beds, (0.560, 0.305, 0.205), 0.75 * smooth(0.122, 0.140, y))
        c = c * (1 - cliff)[:, None] + beds * cliff[:, None]
        # Outside: brown plain, white where broken limestone lies
        plain = smooth(0.985, 1.02, r)
        o = paint(colour(x, (0.665, 0.530, 0.375)), (0.760, 0.655, 0.490), smooth(-0.2, 0.4, patch))
        o = paint(o, (0.870, 0.835, 0.745), 0.85 * smooth(0.02, 0.32, noise(x * 5, z * 5, 0, 94) + 0.25 * fine) * smooth(1.55, 1.02, r))
        c = c * (1 - plain)[:, None] + o * plain[:, None]
        kind = mix(0.0, 0.5, np.maximum(plain * smooth(1.10, 1.4, r), floor))
        return c, kind.astype(np.float32), np.zeros_like(x)

    rng = np.random.default_rng(12)
    plants = strew(rng, 60, lambda px, pz: smooth(0.985, 1.0, look_up(r_, px, pz)) * smooth(1.30, 1.02, look_up(r_, px, pz)), (0.014, 0.036), [PALE_BOULDER], height, 0.03)
    plants += strew(rng, 150, lambda px, pz: np.maximum(smooth(1.05, 1.2, look_up(r_, px, pz)), 0.5 * smooth(0.55, 0.4, look_up(r_, px, pz))) * rim(px, pz, 0.8, 0.98), (0.009, 0.015), [BUSH, SPINIFEX], height, 0.03)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.74, 1.04), smooth(1.25, 1.1, look_up(r_, px, pz))), plants=plants, radius=0.84, look=(-0.35, 0.0), wall=(1.6, 0.9))


def mount_kailash():
    x, z = grid()
    beds = 0.034                    # how thick the beds of rock are
    def peak(x, z):
        """The four faces, 0 at their foot and 1 at the top"""
        d = rounded_square(x + 0.02, z + 0.08, 0.565, 9.0, 0.24)
        return 1 - d + 0.045 * fractal(x * 3.5, z * 3.5, 0, 101, 4)
    p = peak(x, z)
    # The great cleft in the face towards us
    side = (x + 0.02) * np.cos(0.62) - (z + 0.06) * np.sin(0.62)
    cleft = np.exp(-(np.abs(x + 0.055 + 0.10 * (z + 0.06)) / 0.020) ** 1.4) * smooth(0.0, 0.10, z + 0.02)
    dome = np.clip(p, 0, 1)
    # Steep walls that curve over into a dome of ice
    # Straight sides that meet in edges, and only the top is round
    tower = 1.22 * (dome * 0.97 + 0.10 * dome * dome - 0.16 * smooth(0.74, 1.05, dome)) - 0.060 * cleft * smooth(0.05, 0.2, dome) * smooth(0.85, 0.6, dome)
    # Brown shoulders around it, cut by valleys
    far = np.hypot(x, z * 1.08)
    base = 0.34 * np.clip(1 - far / 1.0, 0, 1) ** 0.85
    # Lower mountains stand before it on both sides
    for (mx, mz, reach, high) in ((-0.55, 0.34, 0.50, 0.30), (0.54, 0.38, 0.52, 0.32), (0.62, -0.34, 0.46, 0.27), (-0.60, -0.36, 0.46, 0.28)):
        base = np.maximum(base, high * np.clip(1 - np.hypot(x - mx, z - mz) / reach, 0, 1) ** 1.15 * 1.25)
    ridge = ridged(x * 2.6 + 3, z * 2.6, 0, 103, 3)
    base = base * (0.34 + 0.86 * ridge) + 0.03 * fractal(x * 8, z * 8, 0, 104, 3) * smooth(0.95, 0.6, far)
    base, wet = erode(np.maximum(base, 0.0), 90000, seed=6, strength=0.35, capacity=7, steps=70)
    base = np.minimum(base, 0.38)
    height = np.where(dome > 0, mix(base, 0.27, smooth(0, 0.25, dome)) + tower, base)
    height = np.maximum(ndimage.gaussian_filter(height, 0.7), 0.004)
    p_, foot_ = np.float32(p), np.float32(np.minimum(base, 0.42))

    # Broad ledges, and how far apart: never the same twice
    lines = np.array([0.352, 0.448, 0.545, 0.668, 0.702, 0.842, 0.905])

    def ledge(x, y, z):
        """Where a ledge is, and where the step right below it"""
        at = y + 0.055 * noise(x * 2.2, 0, z * 2.2, 105) + 0.010 * noise(x * 9, 0, z * 9, 112) + 0.05 * x
        out = np.zeros_like(y); cut = np.zeros_like(y)
        for k, line in enumerate(lines):
            here = smooth(0.02, 0.30, noise(x * 3.6 + k * 7.3, k * 3.7, z * 3.6, 106) + 0.25 * noise(x * 11, k * 2.3, z * 11, 115) + 0.05)
            above = at - line
            out = np.maximum(out, here * smooth(-0.004, 0.002, above) * smooth(0.012 + 0.007 * (k % 3), 0.002, above))
            cut = np.maximum(cut, here * smooth(-0.045, -0.006, above) * smooth(0.004, -0.002, above))
        return out, cut

    def carve(x, y, z):
        up = smooth(0.0, 0.08, look_up(p_, x, z)) * smooth(1.34, 1.12, y)
        on, under = ledge(x, y, z)
        # Fine, thin beds all over the rock, and steep flutes between the ledges
        fine = 0.0035 * np.sin(y * 330 + 3 * noise(x * 4, 0, z * 4, 108))
        flutes = 0.011 * noise(x * 15, y * 3.5, z * 15, 109) + 0.005 * noise(x * 38, y * 10, z * 38, 113)
        low = smooth(0.10, 0.18, y) * (1 - up)
        return up * (0.009 * under - 0.007 * on + 0.6 * fine + 1.5 * flutes) + low * 0.010 * noise(x * 18, y * 9, z * 18, 107)

    def surface(p, n):
        x, y, z = p.T
        up = smooth(-0.02, 0.05, look_up(p_, x, z))
        on, under = ledge(x, y, z)
        fine = noise(x * 26, y * 26, z * 26, 110)
        patch = fractal(x * 4, y * 4, z * 4, 111, 3)
        # Bare brown slopes, darker where rock comes out of them
        c = paint(colour(x, (0.485, 0.415, 0.330)), (0.385, 0.335, 0.285), smooth(-0.1, 0.4, patch))
        c = paint(c, (0.330, 0.290, 0.270), 0.8 * smooth(0.80, 0.58, n[:, 1]) * smooth(0.06, 0.14, y))
        c = paint(c, (0.505, 0.470, 0.300), 0.6 * smooth(0.10, 0.03, y))
        kind = 0.16 * smooth(0.72, 0.9, n[:, 1]) * (1 - up)
        # The mountain itself: nearly black conglomerate in thin beds
        rock = paint(colour(x, (0.235, 0.225, 0.240)), (0.355, 0.335, 0.335), smooth(-0.2, 0.8, np.sin(y * 330 + 3 * noise(x * 4, 0, z * 4, 108)) * 0.4 + 0.6 * patch + 0.3 * fine))
        c = c * (1 - up)[:, None] + rock * up[:, None]
        # Snow: the cap, from there tongues down the face where it is less steep, dust higher up, and a white line on each ledge
        cap = smooth(0.94, 1.08, y + 0.16 * patch + 0.05 * fine)
        dust = 0.95 * smooth(0.34, 0.60, n[:, 1] + 0.34 * patch + 0.16 * fine + 0.30 * smooth(0.55, 1.05, y)) * smooth(0.42, 0.90, y + 0.22 * patch)
        gully = np.exp(-(np.abs(x + 0.055 + 0.10 * (z + 0.06)) / 0.013) ** 2) * smooth(0.0, 0.05, z)
        snow = up * np.maximum.reduce([cap, dust, 0.80 * on, 0.95 * gully])
        snow = np.maximum(snow, (1 - up) * smooth(0.24, 0.36, y + 0.14 * patch) * smooth(0.66, 0.88, n[:, 1]))
        c = paint(c, (0.955, 0.965, 0.985), snow)
        kind = mix(kind, 0.40, snow)
        return c, kind.astype(np.float32), (0.05 * snow).astype(np.float32)

    rng = np.random.default_rng(14)
    plants = strew(rng, 34, lambda px, pz: smooth(0.10, 0.04, look_up(height, px, pz)) * rim(px, pz, 0.85, 1.0), (0.014, 0.034), [BOULDER], height, 0.04)
    plants += strew(rng, 60, lambda px, pz: smooth(0.08, 0.03, look_up(height, px, pz)) * rim(px, pz, 0.85, 1.0), (0.009, 0.014), [SPINIFEX, BUSH], height, 0.03)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.84, 1.06), smooth(0.02, 0.05, look_up(height, px, pz))), plants=plants, radius=0.90, look=(-0.30, 0.0), wall=(1.5, 1.0))


def rock_of_gibraltar():
    x, z = grid()
    # Turned by a quarter: its northern end, a sheer wall, stands in the west, where the sun is, and its gentle western side looks at us.
    def crest(x):
        """Height of the ridge from end to end: three summits, then ever lower towards Europa Point"""
        return 1.25 * (0.545 * smooth(-0.79, -0.715, x) - 0.075 * smooth(-0.62, -0.42, x) + 0.055 * np.exp(-((x + 0.17) / 0.12) ** 2) + 0.040 * np.exp(-((x - 0.13) / 0.10) ** 2)
                - 0.24 * smooth(0.10, 0.55, x) - 0.20 * smooth(0.55, 0.80, x))
    wander = 0.045 * np.sin(x * 4.2 + 0.6) + 0.030 * noise(x * 4, 0, 0, 121)
    top = crest(x) + 0.020 * noise(x * 10, 0, 0, 122) * smooth(-0.8, -0.6, x)
    south = z + 0.27 - wander             # from the ridge towards us
    wide = 0.90 - 0.20 * smooth(0.0, 0.8, np.abs(x + 0.1)) - 0.10 * smooth(-0.55, -0.78, x)
    gentle = np.clip(1 - south / wide, 0, 1)
    # A steep upper slope, a break, and terraces lower down
    spine = 0.050 * np.exp(-np.abs(south) / 0.022) * (0.6 + 0.8 * np.abs(noise(x * 16, 0, 0, 142))) * smooth(-0.72, -0.66, x) * smooth(0.62, 0.45, x)
    front = top * (0.76 * gentle ** 1.25 + 0.24 * smooth(0.42, 0.95, gentle)) + 0.028 * fractal(x * 7, z * 7, 0, 123, 3) * smooth(0, 0.25, gentle) * smooth(1, 0.8, gentle)
    # Behind the ridge a wall falls to slopes of blown sand
    behind = -south
    back = np.maximum(top * smooth(0.13, 0.015, behind + 0.02 * noise(x * 12, z * 4, 0, 124)), 0.27 * np.clip(1 - behind / 0.40, 0, 1) ** 1.2 * smooth(-0.70, -0.5, x) * smooth(0.6, 0.3, x))
    height = np.where(south > 0, front, back) + spine
    # The northern wall, straight down
    wall = -0.735 + 0.030 * noise(z * 6, 1, 0, 125) + 0.016 * noise(z * 17, 2, 0, 126)
    height = height * smooth(wall - 0.018, wall + 0.018, x) * smooth(0.66, 0.50, z)
    talus = 0.12 * np.clip(1 - (wall - x) / 0.13, 0, 1) ** 1.3 * (x < wall + 0.03) * smooth(0.46, 0.20, np.abs(z - 0.02))
    height = np.maximum(height * smooth(0.90, 0.80, x), talus)
    gully = 1 - ridged(x * 7 + 0.6 * z, z * 1.5, 0, 127, 2)
    height = height - 0.10 * gully * smooth(0.04, 0.16, height) * smooth(0.95, 0.75, gentle) * (south > 0)
    height = np.maximum(ndimage.gaussian_filter(height, 0.7), 0.004)
    south_ = np.float32(south)
    high_ = np.float32(ndimage.maximum_filter(height, 25))

    def carve(x, y, z):
        # Limestone in beds that lean to the west; joints cut them into towers and slabs
        bed = y * 1.0 - x * 0.45 + 0.25 * z
        sheer = np.maximum(smooth(-0.66, -0.72, x), smooth(0.02, -0.02, look_up(south_, x, z))) * smooth(0.05, 0.10, y) * smooth(0.0, 0.12, look_up(high_, x, z) - y)
        slabs = 0.010 * np.sin(bed * 120 + 4 * noise(x * 4, y * 4, z * 4, 128)) + 0.024 * noise(x * 13, y * 5, z * 13, 129) + 0.009 * noise(x * 34, y * 16, z * 34, 130)
        rocks = 0.010 * smooth(0.10, 0.35, noise(x * 9, y * 9, z * 9, 131)) * noise(x * 24, y * 24, z * 24, 132)
        return sheer * slabs + (1 - sheer) * rocks * smooth(0.06, 0.12, y)

    def surface(p, n):
        x, y, z = p.T
        south = look_up(south_, x, z)
        fine = noise(x * 28, y * 28, z * 28, 133)
        patch = fractal(x * 6, y * 6, z * 6, 134, 3)
        c = paint(colour(x, (0.700, 0.685, 0.640)), (0.845, 0.825, 0.770), smooth(-0.2, 0.5, patch + 0.3 * fine))
        # Streaks of rust and soot below its caves
        streak = noise(x * 24, y * 2.2, z * 24, 135)
        c = paint(c, (0.480, 0.455, 0.420), 0.60 * smooth(0.1, 0.5, streak) * smooth(0.75, 0.5, n[:, 1]))
        c = paint(c, (0.690, 0.540, 0.380), 0.45 * smooth(0.25, 0.6, noise(x * 9, y * 3, z * 9, 136)) * smooth(0.75, 0.5, n[:, 1]))
        # Thick scrub on all that is not a wall
        green = smooth(0.40, 0.55, n[:, 1] + 0.20 * patch + 0.08 * fine - 0.10 * smooth(0.25, 0.45, y) - 0.55 * smooth(0.075, 0.015, np.abs(south)) + 0.16 * noise(x * 4, z * 4, 0, 140)) * smooth(-0.71, -0.68, x)
        green = np.maximum(green * smooth(-0.03, 0.0, south), 0.55 * green * smooth(0.0, 0.3, patch))
        brush = paint(colour(x, (0.285, 0.310, 0.190)), (0.405, 0.410, 0.260), smooth(-0.4, 0.6, fractal(x * 17, z * 17, y * 17, 137, 3)))
        c = c * (1 - green)[:, None] + brush * green[:, None]
        kind = green.copy()
        sand = smooth(-0.10, -0.15, south) * smooth(0.55, 0.75, n[:, 1]) * smooth(0.27, 0.22, y) * smooth(-0.66, -0.56, x)
        c = paint(c, (0.800, 0.710, 0.530), sand)
        kind = mix(kind, 0.5, sand)
        low = smooth(0.035, 0.012, y)
        c = paint(c, (0.385, 0.415, 0.235), low * (1 - sand))
        kind = mix(kind, 0.95, low * (1 - sand))
        return c, kind.astype(np.float32), np.zeros_like(x)

    rng = np.random.default_rng(16)
    lean = np.float32(np.hypot(*np.gradient(ndimage.gaussian_filter(height, 1.5), x[0, 1] - x[0, 0])))
    wild = lambda px, pz: smooth(1.5, 0.9, look_up(lean, px, pz)) * smooth(0.02, 0.05, look_up(height, px, pz)) * smooth(0.02, 0.06, look_up(south_, px, pz)) * smooth(-0.70, -0.64, px)
    thick = lambda px, pz: smooth(-0.02, 0.22, fractal(px * 4.5, pz * 4.5, 0, 138, 2))
    village = lambda px, pz: smooth(0.10, 0.07, np.abs(look_up(height, px, pz) - 0.035) + 0.5 * np.abs(px + 0.20) ** 2) * (pz > 0.1)
    homes = strew(rng, 26, lambda px, pz: village(px, pz) * smooth(0.48, 0.40, np.abs(px + 0.20)) * smooth(0.60, 0.52, pz) * smooth(0.8, 0.5, look_up(lean, px, pz)), (0.034, 0.046), [HOUSE], height, 0.058)
    there = np.array([(h[1], h[3]) for h in homes]).reshape(-1, 2)
    free = lambda px, pz: np.array([1.0 if not len(there) or np.hypot(there[:, 0] - a, there[:, 1] - b).min() > 0.040 else 0.0 for a, b in zip(px, pz)])
    plants = homes + strew(rng, 300, lambda px, pz: wild(px, pz) * thick(px, pz) * free(px, pz), (0.009, 0.024), [BUSH], height, 0.016)
    plants += strew(rng, 120, lambda px, pz: wild(px, pz) * thick(px, pz) * smooth(0.42, 0.10, look_up(height, px, pz)) * free(px, pz), (0.034, 0.080), [DESERT_OAK, OAK, DESERT_OAK], height, 0.024)
    plants += strew(rng, 22, lambda px, pz: smooth(0.16, 0.08, look_up(height, px, pz)) * smooth(-0.70, -0.76, px) * rim(px, pz, 0.85, 1.0), (0.018, 0.040), [PALE_BOULDER], height, 0.03)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.70, 0.90), smooth(0.02, 0.05, look_up(height, px, pz))), plants=plants, radius=0.86, look=(-0.85, 0.0), wall=(0.9, 1.5))


def mount_fuji():
    x, z = grid()
    far = np.hypot(x, z) * (1 + 0.035 * noise(x * 1.7, z * 1.7, 0, 141))
    turn = np.arctan2(z, x); u, v = np.cos(turn), np.sin(turn)
    # The curve everybody knows: hardly rising far out, then ever steeper up to a blunt top
    t = np.clip(1 - far / 0.99, 0, 1)
    height = 1.04 * (0.17 * t + 0.83 * t ** 1.85)
    # Gullies between ribs of lava, straight down
    height = height - 0.034 * (1 - ridged(u * 6, v * 6, far * 1.5, 142, 3)) * smooth(0.12, 0.45, t) * smooth(0.99, 0.90, t)
    height, wet = erode(height, 70000, seed=9, strength=0.25, capacity=5, steps=80)
    # The crater, with a rim of eight summits, and the hole that the last eruption tore into the side
    lip = 0.075 * (1 + 0.10 * np.sin(turn * 8 + 1))
    crown = 0.890 + 0.012 * np.sin(turn * 8 + 1) + 0.006 * noise(u * 5, v * 5, 0, 143)
    height = np.minimum(height, crown)
    height = np.where(far < lip, crown - 0.075 * smooth(1.0, 0.35, far / lip), height)
    hole = np.hypot((x - 0.235) / 0.085, (z - 0.265) / 0.065)
    height = height - 0.055 * smooth(1.0, 0.25, hole) + 0.022 * np.exp(-((hole - 1.15) / 0.22) ** 2)
    height = np.maximum(ndimage.gaussian_filter(height, 0.6), 0.004)
    wet_ = np.float32(ndimage.gaussian_filter(np.log1p(wet), 1.0)); far_ = np.float32(far)

    def carve(x, y, z):
        return 0.0040 * noise(x * 40, y * 40, z * 40, 144) * smooth(0.20, 0.35, y) + 0.006 * noise(x * 16, y * 16, z * 16, 145) * smooth(0.10, 0.2, y)

    def surface(p, n):
        x, y, z = p.T
        turn = np.arctan2(z, x); u, v = np.cos(turn), np.sin(turn)
        patch = fractal(x * 5, y * 5, z * 5, 146, 3)
        rib = ridged(u * 6, v * 6, np.hypot(x, z) * 1.5, 142, 3)
        streak = noise(u * 26, v * 26, y * 2.5, 147)
        # Woods at the foot, thinner higher up, then lava and cinders in dark red and violet grey
        c = paint(colour(x, (0.255, 0.330, 0.175)), (0.350, 0.385, 0.215), smooth(-0.2, 0.4, patch))
        kind = np.ones_like(x)
        bare = smooth(0.19, 0.32, y + 0.09 * patch + 0.05 * streak)
        lava = paint(colour(x, (0.345, 0.290, 0.285)), (0.455, 0.345, 0.310), smooth(-0.3, 0.5, streak + 0.5 * patch))
        c = c * (1 - bare)[:, None] + lava * bare[:, None]
        kind = mix(kind, 0.10, bare)
        # Snow reaches down in the gullies in long tongues, and the ribs stay dark
        snow = smooth(0.0, 0.10, y - 0.50 + 0.42 * (0.72 - rib) + 0.05 * streak + 0.04 * patch)
        c = paint(c, (0.965, 0.970, 0.985), snow)
        kind = mix(kind, 0.42, snow)
        pit = smooth(0.070, 0.045, np.hypot(x, z)) * smooth(0.5, 0.7, y)
        c = paint(c, (0.36, 0.31, 0.30), 0.8 * pit)
        return c, kind.astype(np.float32), (0.05 * snow).astype(np.float32)

    rng = np.random.default_rng(21)
    low = lambda px, pz: smooth(0.25, 0.17, look_up(height, px, pz)) * rim(px, pz, 0.86, 1.0)
    belt = lambda px, pz: smooth(0.36, 0.24, look_up(height, px, pz)) * smooth(0.18, 0.24, look_up(height, px, pz)) * smooth(0.0, 0.25, noise(px * 7, pz * 7, 0, 149))
    plants = strew(rng, 130, belt, (0.026, 0.044), [PINE, COLD_PINE], height, 0.022)
    plants += strew(rng, 380, lambda px, pz: low(px, pz) * smooth(-0.2, 0.15, noise(px * 5, pz * 5, 0, 148)), (0.040, 0.066), [PINE, PINE, OAK], height, 0.026)
    plants += strew(rng, 26, lambda px, pz: smooth(0.08, 0.03, look_up(height, px, pz)) * rim(px, pz, 0.88, 1.02) * smooth(-0.1, 0.5, pz), (0.060, 0.085), [CHERRY], height, 0.05)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.84, 1.06), smooth(0.03, 0.07, look_up(height, px, pz))), plants=plants, radius=0.90, look=(-0.35, 0.0), wall=(1.5, 0.6))


def krakatoa():
    x, z = grid()
    turn = np.arctan2(z, x); u, v = np.cos(turn), np.sin(turn)
    far = np.hypot(x, z)
    shore = 0.735 + 0.10 * noise(u * 1.6, v * 1.6, 0, 151) + 0.05 * noise(u * 4, v * 4, 0, 152)
    t = np.clip(1 - far / shore, 0, 1)
    # Slopes of loose cinders, as steep as they can lie, on an apron of lava
    height = 0.16 * t ** 0.8 + 0.64 * np.clip((t - 0.22) / 0.78, 0, 1) ** 1.18
    # Tongues of lava that have run down to the sea
    tongues = np.zeros_like(x)
    for (way, wide, seed) in ((2.35, 0.085, 1), (0.95, 0.07, 2), (3.7, 0.08, 3), (-0.9, 0.09, 4)):
        off = np.angle(np.exp(1j * (turn - way - 0.25 * np.sin(far * 7 + seed)))) * far
        tongues = np.maximum(tongues, np.exp(-(np.abs(off) / wide) ** 2.4) * smooth(0.12, 0.22, far))
    height = height + 0.030 * tongues * smooth(0.02, 0.10, t) * (1 + 0.5 * noise(x * 22, z * 22, 0, 153))
    height = height - 0.020 * (1 - ridged(u * 7, v * 7, 0, 154, 2)) * smooth(0.1, 0.3, t) * smooth(0.95, 0.8, t) * (1 - tongues)
    # The crater, open towards the west
    mouth = 0.125
    lip = 0.655 + 0.020 * noise(u * 3, v * 3, 0, 155) - 0.075 * smooth(0.75, 0.2, np.abs(np.angle(np.exp(1j * (turn - 2.35)))))
    height = np.minimum(height, lip)
    height = np.where(far < mouth, np.minimum(height, lip - 0.13 * smooth(1.0, 0.45, far / mouth)), height)
    height = np.where(far > shore, -0.10 * smooth(0, 0.10, far - shore), height)
    height = ndimage.gaussian_filter(height, 0.7)
    tongues_ = np.float32(tongues); height_ = np.float32(height)

    def carve(x, y, z):
        rough = look_up(tongues_, x, z)
        return 0.014 * rough * noise(x * 34, y * 34, z * 34, 156) + 0.005 * noise(x * 26, y * 26, z * 26, 157) + 0.012 * smooth(0.055, 0.02, y) * noise(x * 18, y * 18, z * 18, 158)

    def surface(p, n):
        x, y, z = p.T
        far = np.hypot(x, z)
        patch = fractal(x * 5, y * 5, z * 5, 159, 3)
        turn = np.arctan2(z, x); u, v = np.cos(turn), np.sin(turn)
        streak = noise(u * 24, v * 24, y * 3, 160)
        c = paint(colour(x, (0.235, 0.215, 0.215)), (0.345, 0.300, 0.285), smooth(-0.3, 0.5, streak + patch))
        c = paint(c, (0.430, 0.275, 0.210), 0.6 * smooth(0.0, 0.5, patch) * smooth(0.25, 0.55, y))
        rough = look_up(tongues_, x, z)
        c = paint(c, (0.150, 0.140, 0.145), 0.8 * rough)
        # Yellow of sulphur around the mouth
        c = paint(c, (0.760, 0.690, 0.330), 0.55 * smooth(0.20, 0.13, far) * smooth(0.1, 0.4, noise(x * 16, z * 16, 0, 161)) * smooth(0.5, 0.6, y))
        kind = np.zeros_like(x)
        # Pioneers of the green on the lee side, and a black beach
        green = smooth(0.17, 0.09, y + 0.05 * patch) * smooth(0.02, 0.045, y) * smooth(-0.05, 0.25, noise(x * 3.2 + 5, z * 3.2, 0, 162) + 0.25 * x) * (1 - rough)
        c = paint(c, (0.290, 0.400, 0.170), green)
        kind = mix(kind, 1.0, green)
        beach = smooth(0.035, 0.012, y)
        c = paint(c, (0.270, 0.250, 0.240), beach * (1 - green))
        kind = mix(kind, 0.5, beach * (1 - green))
        # Glow: in the mouth, and in the cracks of the youngest tongue
        crack = smooth(0.16, 0.02, np.abs(noise(x * 15, y * 15, z * 15, 163)))
        way = np.abs(np.angle(np.exp(1j * (turn - 2.35 - 0.25 * np.sin(far * 7 + 1))))) * far
        young = np.exp(-(way / 0.034) ** 2) * smooth(0.62, 0.40, far) * smooth(0.10, 0.16, far)
        glow = np.clip(smooth(0.105, 0.05, far) * smooth(0.4, 0.5, y) + young * (0.35 + 0.65 * crack), 0, 1)
        c = paint(c, (1.0, 0.36, 0.07), glow)
        return c, kind.astype(np.float32), np.where(glow > 0.02, 0.5 + 0.5 * glow, 0.0).astype(np.float32)

    rng = np.random.default_rng(23)
    green = lambda px, pz: smooth(0.16, 0.10, look_up(height_, px, pz)) * smooth(0.03, 0.05, look_up(height_, px, pz)) * smooth(0.0, 0.25, noise(px * 3.2 + 5, pz * 3.2, 0, 162) + 0.25 * px) * (1 - look_up(tongues_, px, pz))
    plants = strew(rng, 90, green, (0.045, 0.080), [PALM, JUNGLE, JUNGLE], height, 0.030)
    return Solid(height, carve, surface, lambda px, pz: smooth(-0.045, -0.02, look_up(height_, px, pz)), plants=plants, radius=0.82, look=(-0.55, 0.0), wall=(1.4, 0.7))


def sri_pada():
    x, z = grid()
    turn = np.arctan2(z, x); u, v = np.cos(turn), np.sin(turn)
    far = np.hypot(x + 0.02, z + 0.05)
    # A broad wooded mountain, and on it a steep cone with walls of bare gneiss, rounded at the top
    ridge = ridged(x * 2.3 + 1, z * 2.3, 0, 171, 3)
    shoulder = 0.50 * np.clip(1 - far / 1.0, 0, 1) ** 1.0 * (0.62 + 0.52 * ridge)
    d = far / (0.60 + 0.05 * np.sin(turn * 3 + 0.5) + 0.03 * noise(u * 3, v * 3, 0, 172))
    cone = 1.02 * np.clip(1 - d, 0, 1) ** 0.94
    cone = cone - 0.035 * (1 - ridged(u * 4.5, v * 4.5, far * 2, 173, 2)) * smooth(0.0, 0.2, 1 - d) * smooth(0.95, 0.6, 1 - d)
    height = np.minimum(shoulder, 0.30) + cone
    height, wet = erode(np.maximum(height, 0), 60000, seed=11, strength=0.25, capacity=5, steps=70)
    # Room for the shrine
    height = np.where(far < 0.052, np.minimum(height, 1.215), height)
    height = np.maximum(ndimage.gaussian_filter(height, 0.7), 0.004)
    height_ = np.float32(height); d_ = np.float32(d)

    def carve(x, y, z):
        wall = smooth(0.34, 0.44, y) * smooth(1.20, 1.10, y)
        bed = y + 0.18 * x + 0.08 * noise(x * 3, y * 3, z * 3, 174)
        return wall * (0.013 * np.sin(bed * 62) * smooth(-0.2, 0.3, noise(x * 5, y * 5, z * 5, 175)) + 0.022 * noise(x * 9, y * 6, z * 9, 176)) + 0.010 * noise(x * 24, y * 24, z * 24, 177) * smooth(0.06, 0.15, y)

    def surface(p, n):
        x, y, z = p.T
        patch = fractal(x * 6, y * 6, z * 6, 178, 3)
        fine = noise(x * 30, y * 30, z * 30, 179)
        c = paint(colour(x, (0.170, 0.265, 0.115)), (0.300, 0.380, 0.170), smooth(-0.3, 0.5, patch + 0.4 * fine))
        kind = np.ones_like(x)
        # Bare where it is too steep for anything to hold on
        rock = smooth(0.72, 0.54, n[:, 1] + 0.26 * patch) * smooth(0.32, 0.42, y)
        stone = paint(colour(x, (0.385, 0.365, 0.340)), (0.560, 0.530, 0.480), smooth(-0.2, 0.5, noise(x * 20, y * 3, z * 20, 180)))
        c = c * (1 - rock)[:, None] + stone * rock[:, None]
        kind = kind * (1 - rock)
        # The stairs of the pilgrims, winding up from the south
        turn = np.arctan2(x + 0.02, z + 0.05)
        way = 0.42 * np.sin(y * 15 + 0.6) * smooth(0.95, 0.5, y)
        stairs = np.exp(-((np.angle(np.exp(1j * (turn - way))) * np.hypot(x + 0.02, z + 0.05)) / 0.008) ** 2) * smooth(0.05, 0.10, y)
        c = paint(c, (0.800, 0.745, 0.620), 0.9 * stairs)
        yard = smooth(0.060, 0.050, np.hypot(x + 0.02, z + 0.05)) * smooth(1.14, 1.18, y)
        c = paint(c, (0.700, 0.660, 0.580), yard)
        kind = mix(kind, 0.2, np.maximum(stairs, yard))
        return c, kind.astype(np.float32), np.zeros_like(x)

    rng = np.random.default_rng(25)
    lean = np.float32(np.hypot(*np.gradient(ndimage.gaussian_filter(height, 1.5), x[0, 1] - x[0, 0])))
    wood = lambda px, pz: smooth(1.9, 1.3, look_up(lean, px, pz)) * smooth(0.46, 0.34, look_up(height_, px, pz)) * rim(px, pz, 0.88, 1.0)
    plants = strew(rng, 470, wood, (0.048, 0.080), [JUNGLE], height, 0.026)
    plants += strew(rng, 120, lambda px, pz: smooth(0.42, 0.55, look_up(height_, px, pz)) * smooth(1.18, 1.10, look_up(height_, px, pz)) * smooth(3.4, 2.0, look_up(lean, px, pz)), (0.010, 0.016), [BUSH], height, 0.016)
    plants.append((SHRINE, -0.02, 1.208, -0.05, 0.105))
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.84, 1.06), smooth(0.04, 0.08, look_up(height, px, pz))), plants=plants, radius=0.92, look=(-0.35, 0.0), wall=(1.2, 0.8))


def cerro_de_potosi():
    x, z = grid()
    turn = np.arctan2(z, x); u, v = np.cos(turn), np.sin(turn)
    far = np.hypot(x, z) * (1 + 0.05 * noise(x * 1.8, z * 1.8, 0, 181))
    t = np.clip(1 - far / 0.97, 0, 1)
    height = 1.16 * (0.90 * t ** 1.14 + 0.10 * t ** 2.4)
    # Broad shoulders with hollows between them, and a smaller hill at its side
    height = height - 0.120 * (1 - ridged(u * 2.6 + 2, v * 2.6, 0, 182, 3)) * smooth(0.05, 0.35, t) * smooth(1.0, 0.75, t)
    height = np.maximum(height, 0.27 * np.clip(1 - np.hypot(x - 0.42, z - 0.44) / 0.36, 0, 1) ** 1.1)
    height, wet = erode(height, 90000, seed=13, strength=0.35, capacity=7, steps=70)
    # Four centuries of digging: roads around it, terraces, and heaps of spoil below each mouth
    road = np.zeros_like(x)
    for (level, tilt, seed) in ((0.17, 0.05, 1), (0.34, -0.05, 2), (0.52, 0.045, 3), (0.70, -0.03, 4), (0.88, 0.02, 5)):
        at = level + tilt * np.sin(turn + seed)
        road = np.maximum(road, np.exp(-((height - at) / 0.0085) ** 2) * smooth(-0.35, 0.0, np.sin(turn * 1.0 + seed * 1.9) + 0.4))
    heaps = np.zeros_like(x)
    rng = np.random.default_rng(27)
    mouths = []
    for i in range(17):
        way = 1.57 + rng.uniform(-1.9, 1.9); away = rng.uniform(0.20, 0.62)
        mx, mz = np.cos(way) * away, np.sin(way) * away
        mouths.append((mx, mz))
        # Fans that open downhill
        along = (x - mx) * np.cos(way) + (z - mz) * np.sin(way); across = (z - mz) * np.cos(way) - (x - mx) * np.sin(way)
        fan = smooth(-0.01, 0.015, along) * smooth(0.17, 0.05, along) * np.exp(-(across / (0.018 + 0.28 * np.maximum(along, 0))) ** 4)
        heaps = np.maximum(heaps, fan)
    height = height + 0.020 * heaps - 0.004 * road
    height = np.maximum(ndimage.gaussian_filter(height, 0.6), 0.004)
    road_, heaps_, t_ = (np.float32(a) for a in (road, heaps, t))

    def carve(x, y, z):
        return 0.010 * noise(x * 18, y * 18, z * 18, 183) * smooth(0.06, 0.2, y) + 0.005 * noise(x * 40, y * 40, z * 40, 184) + 0.022 * smooth(0.85, 1.05, y) * noise(x * 12, y * 5, z * 12, 185)

    def surface(p, n):
        x, y, z = p.T
        patch = fractal(x * 3.2, y * 3.2, z * 3.2, 186, 4)
        band = noise(x * 2 + 4, y * 9 + 1.5 * patch, z * 2, 187)
        # Rust, ochre, rose and grey: ores of silver, tin and iron
        c = paint(colour(x, (0.505, 0.365, 0.285)), (0.605, 0.465, 0.345), smooth(-0.1, 0.45, band))
        c = paint(c, (0.435, 0.285, 0.230), 0.80 * smooth(0.05, 0.45, -band + 0.3 * patch))
        c = paint(c, (0.560, 0.410, 0.360), 0.5 * smooth(0.1, 0.4, noise(x * 5, y * 5, z * 5, 188)))
        c = paint(c, (0.430, 0.360, 0.320), 0.7 * smooth(0.95, 1.22, y + 0.12 * patch))
        heap = look_up(heaps_, x, z)
        c = paint(c, (0.625, 0.575, 0.510), 0.70 * smooth(0.2, 0.7, heap) * (0.6 + 0.4 * smooth(-0.3, 0.3, noise(x * 26, y * 26, z * 26, 189))))
        c = paint(c, (0.665, 0.565, 0.440), 0.85 * look_up(road_, x, z))
        foot = smooth(0.09, 0.03, y + 0.03 * patch)
        c = paint(c, (0.560, 0.505, 0.335), foot)
        kind = mix(0.0, 0.75, foot)
        return c, kind.astype(np.float32), np.zeros_like(x)

    plants = [(MINE, float(mx), float(look_up(height, np.array([mx]), np.array([mz]))[0]), float(mz), 0.030) for (mx, mz) in mouths]
    plants += strew(rng, 46, lambda px, pz: smooth(0.2, 0.6, look_up(heaps_, px, pz)) + 0.25 * smooth(0.10, 0.04, look_up(height, px, pz)), (0.010, 0.022), [RED_BOULDER], height, 0.03)
    plants += strew(rng, 110, lambda px, pz: smooth(0.12, 0.05, look_up(height, px, pz)) * rim(px, pz, 0.86, 1.0), (0.009, 0.015), [SPINIFEX, BUSH], height, 0.03)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.84, 1.06), smooth(0.04, 0.08, look_up(height, px, pz))), plants=plants, radius=0.90, look=(-0.40, 0.0), wall=(1.3, 0.7))


def mount_sinai():
    x, z = grid()
    # Red granite, split by joints into towers and slabs that stand in rows
    turn = 0.45
    a, b = x * np.cos(turn) + z * np.sin(turn), z * np.cos(turn) - x * np.sin(turn)
    far = rounded_square(x, z + 0.04, 0.93, 2.4, 0.4)
    t = np.clip(1 - far + 0.10 * fractal(x * 3, z * 3, 0, 191, 3), 0, 1)
    near, second, name = cells(a * 2.7 + 0.3 * noise(x * 3, z * 3, 0, 192), b * 4.1 + 0.3 * noise(x * 3, z * 3, 1, 192), 0, 193)
    near2, second2, name2 = cells(a * 7 + 0.2 * noise(x * 6, z * 6, 0, 202), b * 9, 0, 194)
    joint = smooth(0.0, 0.16, second - near); joint2 = smooth(0.0, 0.20, second2 - near2)
    high = smooth(0.18, 0.42, t)
    height = 0.98 * t ** 1.22 * mix(0.86, (0.66 + 0.40 * name) * (0.80 + 0.20 * joint), high) + (0.050 * (name2 - 0.5) - 0.030 * (1 - joint2)) * high
    # The summit, a block on its own
    peak = 1.24 * np.clip(1 - rounded_square(x + 0.03, z + 0.06, 0.47, 2.8, 0.9), 0, 1) ** 0.50 * (0.86 + 0.06 * name2 + 0.08 * joint2)
    height = np.maximum(height, peak * 0.98)
    height = np.maximum(height, 0)
    height, _ = erode(height, 60000, seed=15, strength=0.3, capacity=6, steps=60, hardness=0.9 * smooth(0.3, 0.45, height))
    # Rubble fills the valleys between
    height = settle(height, 2.6, 14)
    rubble = settle(height, 0.95, 160, where=smooth(0.42, 0.28, height) * 0.9)
    height = np.where(height < 0.40, mix(height, rubble, 0.72), height)
    height = np.maximum(ndimage.gaussian_filter(height, 0.6), 0.004)
    height_ = np.float32(height)
    lean = np.float32(np.hypot(*np.gradient(ndimage.gaussian_filter(height, 1.2), x[0, 1] - x[0, 0])))

    def carve(x, y, z):
        up = smooth(0.05, 0.14, y)
        a, b = x * np.cos(turn) + z * np.sin(turn), z * np.cos(turn) - x * np.sin(turn)
        joints = np.minimum(np.abs(noise(a * 13, y * 1.4, b * 4, 195)), np.abs(noise(a * 4, y * 1.4, b * 15, 196)))
        # Skins of rock peel off and leave round shoulders
        shell = np.sin(y * 70 + 4 * noise(x * 4, y * 4, z * 4, 197))
        return up * smooth(0.22, 0.40, look_up(height_, x, z)) * (0.018 * smooth(0.10, 0.0, joints) + 0.006 * shell * smooth(0.0, 0.3, noise(x * 5, y * 5, z * 5, 198)) + 0.010 * noise(x * 14, y * 9, z * 14, 199)) + 0.004 * noise(x * 36, y * 36, z * 36, 203) * up

    def surface(p, n):
        x, y, z = p.T
        patch = fractal(x * 4, y * 4, z * 4, 200, 3)
        a, b = x * np.cos(turn) + z * np.sin(turn), z * np.cos(turn) - x * np.sin(turn)
        joints = np.minimum(np.abs(noise(a * 13, y * 1.4, b * 4, 195)), np.abs(noise(a * 4, y * 1.4, b * 15, 196)))
        c = paint(colour(x, (0.640, 0.420, 0.310)), (0.745, 0.560, 0.425), smooth(-0.2, 0.4, patch))
        c = paint(c, (0.495, 0.300, 0.225), 0.7 * smooth(0.05, 0.4, noise(x * 8, y * 3, z * 8, 201)))
        c = paint(c, (0.330, 0.215, 0.175), 0.55 * smooth(0.07, 0.0, joints) * smooth(0.25, 0.40, y))
        # Darker, older rock near the top
        c = paint(c, (0.470, 0.340, 0.285), 0.5 * smooth(0.75, 1.1, y + 0.1 * patch))
        rubble = smooth(1.05, 0.75, look_up(lean, x, z)) * smooth(0.45, 0.30, y)
        c = paint(c, (0.760, 0.600, 0.440), 0.8 * rubble)
        kind = 0.30 * rubble
        # Steps cut by monks, from the monastery to the top
        way = 0.05 + 0.13 * np.sin(z * 11 + 0.5) * smooth(0.0, 0.3, z)
        steps = np.exp(-((x - way) / 0.0075) ** 2) * smooth(-0.02, 0.02, z) * smooth(0.02, 0.05, y) * smooth(0.80, 0.70, z)
        c = paint(c, (0.880, 0.780, 0.620), 0.75 * steps)
        return c, kind.astype(np.float32), np.zeros_like(x)

    rng = np.random.default_rng(29)
    plants = strew(rng, 90, lambda px, pz: smooth(0.9, 0.6, look_up(lean, px, pz)) * smooth(0.30, 0.10, look_up(height_, px, pz)) * rim(px, pz, 0.86, 1.0), (0.012, 0.034), [RED_BOULDER], height, 0.03)
    plants += strew(rng, 30, lambda px, pz: smooth(0.06, 0.02, look_up(height_, px, pz)) * rim(px, pz, 0.86, 1.0), (0.010, 0.014), [BUSH], height, 0.04)
    plants.append((MONASTERY, 0.14, float(look_up(height, np.array([0.14]), np.array([0.80]))[0]), 0.80, 0.10))
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.84, 1.04), smooth(0.04, 0.08, look_up(height, px, pz))), plants=plants, radius=0.90, look=(-0.40, 0.0), wall=(1.3, 0.9))


def el_dorado():
    x, z = grid()
    turn = np.arctan2(z, x); u, v = np.cos(turn), np.sin(turn)
    far = np.hypot(x, z * 1.04) * (1 + 0.05 * noise(u * 1.5, v * 1.5, 0, 211))
    # A round lake in a ring of wooded hills, as if a bowl had been set into them
    crest = 0.60 + 0.05 * noise(u * 1.7, v * 1.7, 0, 212)
    top = 0.34 + 0.09 * noise(u * 1.4 + 3, v * 1.4, 0, 213) + 0.10 * smooth(0.3, -0.8, z) - 0.19 * smooth(0.1, 0.9, v)
    inside = np.clip((far - 0.36) / (crest - 0.36), 0, 1)
    outside = np.clip(1 - (far - crest) / (0.99 - crest), 0, 1)
    height = np.where(far < crest, 0.055 + (top - 0.055) * smooth(0, 1, inside) ** 0.85, top * outside ** 1.25)
    ribs = ridged(u * 4, v * 4, far * 1.5, 214, 3)
    height = height * (0.80 + 0.28 * ribs * smooth(0.36, 0.48, far) + 0.20 * smooth(0.48, 0.36, far))
    # The cut in the rim, through which treasure seekers tried to drain it
    off = np.angle(np.exp(1j * (turn - 1.95))) * far
    cut = np.exp(-(np.abs(off) / 0.050) ** 2.2) * smooth(0.40, 0.48, far) * smooth(0.90, 0.72, far)
    height = mix(height, np.minimum(height, 0.085), cut)
    height, wet = erode(np.maximum(height, 0), 50000, seed=17, strength=0.2, capacity=5, steps=60, hardness=0.95 * smooth(0.46, 0.40, far))
    shore = 0.375 + 0.012 * noise(u * 5, v * 5, 0, 215)
    height = np.where(far < shore, 0.050, np.where(far < 0.55, np.maximum(height, (0.054 + 0.10 * np.maximum(far - shore, 0)) * smooth(0.54, 0.46, far)), height))
    height = np.maximum(ndimage.gaussian_filter(height, 0.6), 0.004)
    height = np.where(far < shore - 0.004, 0.050, height)
    far_, cut_, shore_ = np.float32(far), np.float32(cut), np.float32(shore)
    lean = np.float32(np.hypot(*np.gradient(ndimage.gaussian_filter(height, 1.5), x[0, 1] - x[0, 0])))

    def carve(x, y, z):
        cliff = look_up(cut_, x, z)
        dry = smooth(0.38, 0.42, look_up(far_, x, z))
        return dry * (0.010 * noise(x * 16, y * 16, z * 16, 216) + 0.010 * cliff * noise(x * 30, y * 10, z * 30, 217) + 0.005 * noise(x * 36, y * 36, z * 36, 218))

    def surface(p, n):
        x, y, z = p.T
        far, shore, cut = look_up(far_, x, z), look_up(shore_, x, z), look_up(cut_, x, z)
        patch = fractal(x * 5, y * 5, z * 5, 219, 3)
        c = paint(colour(x, (0.215, 0.310, 0.135)), (0.370, 0.420, 0.205), smooth(-0.2, 0.4, patch))
        kind = np.ones_like(x)
        rock = np.maximum(smooth(0.62, 0.45, n[:, 1] + 0.15 * patch), cut * smooth(0.80, 0.60, n[:, 1]))
        c = paint(c, (0.560, 0.470, 0.345), rock * smooth(0.06, 0.09, y))
        kind = mix(kind, 0.0, rock)
        # Emerald water, bright at the edge, with a beach of pale sand
        beach = smooth(shore + 0.030, shore + 0.010, far)
        c = paint(c, (0.720, 0.630, 0.430), beach); kind = mix(kind, 0.5, beach)
        water = smooth(shore + 0.004, shore - 0.006, far)
        deep = smooth(shore - 0.01, shore - 0.16, far)
        lake = paint(colour(x, (0.340, 0.640, 0.480)), (0.080, 0.340, 0.280), deep)
        c = c * (1 - water)[:, None] + lake * water[:, None]
        kind = mix(kind, 0.25, water)
        return c, kind.astype(np.float32), (0.27 * water).astype(np.float32)

    rng = np.random.default_rng(31)
    wood = lambda px, pz: smooth(0.43, 0.47, look_up(far_, px, pz)) * (1 - look_up(cut_, px, pz)) * smooth(2.0, 1.3, look_up(lean, px, pz)) * rim(px, pz, 0.88, 1.0)
    plants = strew(rng, 300, lambda px, pz: wood(px, pz) * (1 - 0.75 * smooth(0.25, 0.40, pz) * smooth(0.62, 0.50, look_up(far_, px, pz))), (0.055, 0.095), [JUNGLE, JUNGLE, JUNGLE, PALM], height, 0.034)
    strand = lambda a, d: (float(np.cos(a) * d), float(np.sin(a) * d))
    at = lambda px, pz: float(look_up(height, np.array([px]), np.array([pz]))[0])
    plants.append((RAFT, 0.02, 0.050, 0.04, 0.180))
    for a in (0.75, 1.02, 2.55, 2.85): px, pz = strand(a, 0.415); plants.append((HUT, px, at(px, pz), pz, 0.060))
    for a in (1.45, 1.66, 2.22, 2.38): px, pz = strand(a, 0.392); plants.append((IDOL, px, at(px, pz), pz, 0.050))
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.86, 1.06), smooth(0.04, 0.08, look_up(height, px, pz))), plants=plants, radius=0.90, look=(-0.30, 0.0), wall=(1.2, 0.8))


def fountain_of_youth():
    x, z = grid()
    # A horseshoe of mossy rock, open towards us. The spring comes out at the back, falls, and fills one basin after the other
    a = np.arctan2(x, -(z + 0.05)); far = np.hypot(x, z + 0.05)
    back = np.cos(a * 0.5) ** 1.2
    edge = 0.37 + 0.05 * noise(np.cos(a) * 2, np.sin(a) * 2, 0, 221) + 0.022 * noise(x * 9, z * 9, 0, 222)
    crag = 0.52 * back * (0.74 + 0.36 * ridged(x * 3.3, z * 3.3, 0, 223, 3))
    wall = smooth(edge - 0.014, edge + 0.014, far)
    # It steps down outwards too, in blocks
    near, second, name = cells(x * 6.5, z * 6.5, 0, 224)
    outer = smooth(0.93, 0.52, far + 0.09 * (name - 0.5))
    rocks = crag * outer * (0.80 + 0.30 * name) * smooth(0.02, 0.35, back)
    land = 0.030 * smooth(1.0, 0.6, far) * (1 + noise(x * 5, z * 5, 0, 225))
    height = np.maximum(land, rocks * wall)
    # The lip over which it falls
    lip = np.exp(-(np.abs(x - 0.01) / 0.066) ** 4) * smooth(-0.20, -0.40, z)
    height = mix(height, np.minimum(height, 0.400 - 0.06 * smooth(-0.45, -0.75, z)), lip * wall)
    # Rims of sinter around round basins, each a little lower than the one before
    water = np.zeros_like(x); level = np.zeros_like(x)
    for (bx, bz, bw, bh) in ((0.02, -0.17, 0.235, 0.118), (-0.155, 0.095, 0.135, 0.083), (0.135, 0.120, 0.155, 0.072), (-0.025, 0.285, 0.140, 0.046), (0.215, 0.360, 0.105, 0.030), (-0.215, 0.330, 0.085, 0.034)):
        d = np.hypot((x - bx) / bw, (z - bz) / (bw * 0.82)) * (1 + 0.10 * noise(x * 7 + bx * 9, z * 7, 0, 226))
        side = bh * smooth(1.30, 1.06, d)
        height = np.maximum(height, side * (d < 1.3))
        pool = d < 1.0
        height = np.where(pool & (wall < 0.5), np.minimum(height, bh - 0.008), height)
        water = np.where(pool & (wall < 0.5), smooth(1.0, 0.94, d), water); level = np.where(pool, bh, level)
    height = np.maximum(ndimage.gaussian_filter(height, 0.55), 0.004)
    water_, wall_, far_, lip_ = np.float32(water), np.float32(wall), np.float32(far), np.float32(lip)
    lean = np.float32(np.hypot(*np.gradient(ndimage.gaussian_filter(height, 1.5), x[0, 1] - x[0, 0])))

    def carve(x, y, z):
        up = smooth(0.06, 0.12, y) * look_up(wall_, x, z) * (1 - 0.8 * look_up(lip_, x, z))
        near, second, name = cells(x * 11, y * 8, z * 11, 227)
        return up * (0.020 * (name - 0.5) + 0.014 * smooth(0.14, 0.0, second - near) + 0.007 * noise(x * 30, y * 30, z * 30, 228))

    def surface(p, n):
        x, y, z = p.T
        wall, far, water = look_up(wall_, x, z), look_up(far_, x, z), look_up(water_, x, z)
        patch = fractal(x * 6, y * 6, z * 6, 229, 3)
        fine = noise(x * 28, y * 28, z * 28, 230)
        c = paint(colour(x, (0.290, 0.410, 0.170)), (0.440, 0.520, 0.240), smooth(-0.2, 0.4, patch)); kind = np.ones_like(x)
        rock = paint(colour(x, (0.420, 0.405, 0.385)), (0.590, 0.565, 0.520), smooth(-0.3, 0.5, patch + 0.4 * fine))
        moss = smooth(0.40, 0.70, n[:, 1] + 0.30 * patch)
        rock = paint(rock, (0.270, 0.390, 0.140), moss)
        up = smooth(0.07, 0.11, y) * wall
        c = c * (1 - up)[:, None] + rock * up[:, None]; kind = mix(kind, moss, up)
        # Sinter: cream, with a blush of gold where water runs over it
        basin = smooth(0.58, 0.48, np.hypot(x, z - 0.06)) * (1 - wall) * smooth(0.018, 0.028, y)
        sinter = paint(colour(x, (0.860, 0.800, 0.680)), (0.800, 0.620, 0.400), smooth(0.85, 0.45, n[:, 1]) * 0.7)
        c = c * (1 - basin)[:, None] + sinter * basin[:, None]; kind = mix(kind, 0.1, basin)
        blue = paint(colour(x, (0.420, 0.780, 0.760)), (0.090, 0.440, 0.540), smooth(0.35, 0.95, water + 0.10 * patch))
        pool = smooth(0.05, 0.30, water)
        c = c * (1 - pool)[:, None] + blue * pool[:, None]; kind = mix(kind, 0.25, pool)
        # The falls: threads of white over dark, wet stone; and the brook that feeds them
        face = np.exp(-(np.abs(x - 0.01) / 0.075) ** 4) * smooth(-0.30, -0.36, z) * smooth(0.10, 0.12, y)
        drop = face * smooth(0.85, 0.5, n[:, 1])
        c = paint(c, (0.185, 0.190, 0.190), 0.85 * drop)
        thread = drop * smooth(-0.15, 0.25, noise(x * 46, y * 4.5, z * 10, 231) + 0.30 * np.exp(-((x - 0.01) / 0.03) ** 2))
        c = paint(c, (0.900, 0.960, 0.970), thread)
        brook = np.exp(-(np.abs(x - 0.01 - 0.05 * np.sin(z * 9)) / 0.030) ** 4) * smooth(-0.36, -0.40, z) * smooth(-0.86, -0.74, z) * smooth(0.5, 0.8, n[:, 1]) * smooth(0.2, 0.3, y)
        c = paint(c, (0.300, 0.620, 0.640), brook)
        kind = mix(kind, 0.25, np.maximum(drop, brook))
        gloss = np.maximum.reduce([0.34 * pool, 0.20 * drop, 0.30 * brook])
        return c, kind.astype(np.float32), gloss.astype(np.float32)

    rng = np.random.default_rng(33)
    crown = lambda px, pz: look_up(wall_, px, pz) * smooth(1.3, 0.8, look_up(lean, px, pz)) * smooth(0.12, 0.20, np.abs(px - 0.01))
    low = lambda px, pz: smooth(0.60, 0.70, np.hypot(px, pz - 0.06)) * smooth(0.10, 0.05, look_up(height, px, pz)) * rim(px, pz, 0.88, 1.0)
    plants = strew(rng, 46, crown, (0.090, 0.150), [OAK, JUNGLE, OAK, CHERRY], height, 0.060)
    plants += strew(rng, 90, lambda px, pz: look_up(wall_, px, pz) * smooth(1.8, 1.0, look_up(lean, px, pz)), (0.014, 0.026), [BUSH, MEADOW], height, 0.025)
    plants += strew(rng, 40, low, (0.100, 0.170), [OAK, CHERRY, OAK, JUNGLE], height, 0.090)
    plants += strew(rng, 110, lambda px, pz: smooth(0.46, 0.54, np.hypot(px, pz - 0.06)) * (1 - look_up(wall_, px, pz)) * smooth(0.95, 0.80, np.hypot(px, pz)), (0.022, 0.040), [FLOWER, MEADOW, FLOWER], height, 0.030)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.82, 1.06), smooth(0.05, 0.09, look_up(height, px, pz))), plants=plants, radius=0.84, look=(-0.18, 0.0), wall=(1.6, 1.3))


def old_faithful():
    x, z = grid()
    turn = np.arctan2(z, x); u, v = np.cos(turn), np.sin(turn)
    far = np.hypot(x, z)
    reach = 0.56 * (1 + 0.16 * noise(u * 1.7, v * 1.7, 0, 241) + 0.05 * noise(u * 5, v * 5, 0, 242))
    t = np.clip(1 - far / reach, 0, 1)
    # A low mound that the water has built, terrace upon terrace, with a cone around the vent
    slope = 0.135 * t ** 0.95 + 0.040 * smooth(0.22, 0.06, far)
    step = 0.0115 * (1 + 0.5 * noise(x * 3, z * 3, 0, 243))
    at = slope / step + 0.55 * noise(x * 11, z * 11, 0, 244)
    terraced = (np.floor(at) + smooth(0.55, 0.95, at - np.floor(at))) * step
    height = mix(slope, terraced, smooth(0.0, 0.08, t) * 0.9) + 0.006 * noise(x * 20, z * 20, 0, 245) * smooth(0.25, 0.05, far)
    vent = np.hypot(x / 0.036, z / 0.024)
    height = height - 0.06 * smooth(1.1, 0.5, vent)
    # Where the water runs off after each eruption
    runs = np.zeros_like(x)
    wind = 0.45 * noise(x * 2.6, z * 2.6, 0, 252) + 0.16 * noise(x * 8, z * 8, 0, 253)
    for (way, wide, seed, until) in ((0.20, 0.014, 1, 0.95), (0.62, 0.020, 2, 0.90), (1.10, 0.024, 3, 1.0), (1.48, 0.013, 4, 0.72), (1.95, 0.021, 5, 0.95), (2.62, 0.016, 6, 0.85), (3.10, 0.022, 7, 1.0), (4.10, 0.018, 8, 0.9), (4.9, 0.016, 9, 0.9), (5.65, 0.020, 10, 1.0)):
        for side in (-1, 1):
            # Each parts further down
            fork = side * 0.17 * smooth(0.34 + 0.02 * seed, 0.62 + 0.02 * seed, far)
            off = np.angle(np.exp(1j * (turn - way - fork - wind))) * far
            breadth = wide * (0.55 + 1.1 * far) * (1 + 0.7 * noise(x * 9, z * 9, 0, 254 + seed))
            runs = np.maximum(runs, np.exp(-(np.abs(off) / breadth) ** 2) * smooth(0.09, 0.20, far) * smooth(until, until * 0.6, far))
    height = height - 0.0075 * runs * smooth(0.02, 0.05, height)
    # Hot springs around it
    pools = np.full(x.shape, 9.0)
    for (px, pz, a, b) in ((-0.60, 0.34, 0.105, 0.072), (0.56, 0.44, 0.080, 0.058), (0.66, -0.20, 0.060, 0.045), (-0.44, -0.52, 0.066, 0.046)):
        pools = np.minimum(pools, np.hypot((x - px) / a, (z - pz) / b) * (1 + 0.16 * noise(x * 8, z * 8, 0, 246)))
    height = np.maximum(height, 0.016 * smooth(1.7, 1.12, pools))
    height = np.where(pools < 1.0, 0.012, height)
    height = np.maximum(ndimage.gaussian_filter(height, 0.5), 0.005 * (1 + noise(x * 6, z * 6, 0, 247)))
    runs_, pools_, t_, vent_ = (np.float32(a) for a in (runs, pools, t, vent))

    def carve(x, y, z):
        up = smooth(0.015, 0.03, y)
        return up * (0.004 * noise(x * 40, y * 40, z * 40, 248) + 0.012 * smooth(0.17, 0.06, np.hypot(x, z)) * np.abs(noise(x * 17, y * 17, z * 17, 249)))

    def surface(p, n):
        x, y, z = p.T
        t, run, pool, vent = look_up(t_, x, z), look_up(runs_, x, z), look_up(pools_, x, z), look_up(vent_, x, z)
        patch = fractal(x * 6, z * 6, 0, 250, 3)
        fine = noise(x * 30, y * 30, z * 30, 251)
        # Grey-white sinter, ash grey where it is old
        c = paint(colour(x, (0.720, 0.695, 0.645)), (0.540, 0.515, 0.475), smooth(-0.25, 0.40, patch + 0.35 * fine))
        c = paint(c, (0.880, 0.870, 0.840), 0.6 * smooth(0.25, 0.08, np.hypot(x, z)))
        c = paint(c, (0.560, 0.510, 0.440), 0.7 * smooth(0.10, 0.0, t) * smooth(-0.3, 0.3, patch))
        # Mats of bacteria: yellow where it is hot, orange, then brown as the water cools
        heat = np.hypot(x, z)
        mat = paint(colour(x, (0.780, 0.640, 0.360)), (0.690, 0.420, 0.230), smooth(0.20, 0.42, heat))
        mat = paint(mat, (0.430, 0.320, 0.215), smooth(0.45, 0.80, heat))
        c0 = c
        wet = smooth(0.15, 0.60, run + 0.18 * fine)
        stain = np.maximum(0.82 * wet, 0.30 * smooth(0.02, 0.25, run + 0.15 * patch))
        c = c * (1 - stain)[:, None] + mat * stain[:, None]
        # Springs: deep blue, turquoise, then rings of yellow and orange
        ring = smooth(1.75, 1.25, pool)
        c = paint(c, (0.770, 0.420, 0.160), 0.85 * ring * smooth(1.05, 1.30, pool))
        c = paint(c, (0.880, 0.740, 0.330), smooth(1.28, 1.14, pool))
        blue = paint(colour(x, (0.300, 0.680, 0.660)), (0.035, 0.235, 0.440), smooth(1.0, 0.45, pool))
        w = smooth(1.06, 0.98, pool)
        c = c * (1 - w)[:, None] + blue * w[:, None]
        hole = smooth(1.15, 0.75, vent)
        c = paint(c, (0.160, 0.260, 0.290), hole)
        # Out there dry grass takes over
        meadow = smooth(0.60, 0.86, np.hypot(x, z) + 0.12 * patch) * (1 - ring) * (1 - 0.8 * wet)
        c = paint(c, (0.560, 0.530, 0.330), meadow)
        kind = mix(0.18, 0.9, meadow)
        gloss = np.maximum.reduce([0.30 * w, 0.18 * wet, 0.30 * hole])
        return c, kind.astype(np.float32), gloss.astype(np.float32)

    rng = np.random.default_rng(35)
    dry = lambda px, pz: smooth(0.72, 0.84, np.hypot(px, pz)) * (look_up(pools_, px, pz) > 1.9) * rim(px, pz, 0.92, 1.03) * smooth(0.75, 0.30, pz - 0.45)
    plants = strew(rng, 70, dry, (0.120, 0.190), [PINE, COLD_PINE, PINE], height, 0.055)
    plants += strew(rng, 60, lambda px, pz: smooth(0.62, 0.75, np.hypot(px, pz)) * (look_up(pools_, px, pz) > 1.8) * rim(px, pz, 0.88, 1.0), (0.012, 0.022), [SPINIFEX, MEADOW], height, 0.035)
    plants += strew(rng, 16, lambda px, pz: smooth(0.60, 0.70, np.hypot(px, pz)) * (look_up(pools_, px, pz) > 1.8), (0.016, 0.034), [PALE_BOULDER], height, 0.05)
    return Solid(height, carve, surface, lambda px, pz: rim(px, pz, 0.82, 1.06), plants=plants, radius=0.84, look=(-0.25, 0.0), wall=(1.5, 1.0))


def great_barrier_reef():
    x, z = grid()
    # Seen from above, through clear water: everything is at the surface, and only its colour tells how deep it lies.
    bend = 0.20 * np.sin(x * 2.4 + 0.7) + 0.09 * noise(x * 3, z * 3, 0, 261)
    across = z - 0.34 - bend * 0.8                 # from the wall towards the open sea
    warp = fractal(x * 3.4, z * 3.4, 0, 262, 3)
    # Passages through which the tide runs
    gap = np.minimum(np.abs(x + 0.47 + 0.10 * np.sin(z * 8)), np.abs(x - 0.34 - 0.09 * np.sin(z * 7)))
    passage = smooth(0.085, 0.030, gap) * smooth(-0.30, -0.10, across)
    wall = smooth(-0.24, -0.10, across + 0.10 * warp) * smooth(0.060, 0.0, across + 0.05 * warp) * (1 - passage)
    near, second, name = cells(x * 4.6 + 0.5 * warp, z * 4.6 + 0.5 * warp, 0, 263)
    bommies = smooth(0.36, 0.22, near) * (name > 0.50) * smooth(-0.12, -0.26, across) * smooth(0.98, 0.72, np.hypot(x, z))
    web = smooth(0.84, 0.93, ridged(x * 5.0, z * 5.0 + 0.4 * x, 0, 264, 2)) * smooth(-0.15, 0.15, noise(x * 2.3, z * 2.3, 0, 271)) * smooth(-0.10, -0.22, across) * smooth(0.95, 0.70, np.hypot(x * 1.05, z))
    cay = np.hypot((x - 0.40) / 0.150, (z + 0.20) / 0.075) * (1 + 0.16 * noise(x * 6, z * 6, 0, 265))
    shoal = smooth(2.3, 1.0, cay)
    height = np.full(x.shape, 0.012) + 0.055 * smooth(1.0, 0.25, cay)
    height = ndimage.gaussian_filter(height, 1.0)
    inside = smooth(0.02, -0.06, across)
    f = lambda a: np.float32(a)
    wall_, bom_, web_, cay_, across_, pass_, inside_, warp_ = map(f, (wall, bommies, web, cay, across, passage, inside, warp))

    def carve(x, y, z): return 0 * x

    def surface(p, n):
        x, y, z = p.T
        wall, bom, web, cay, across, passage, inside, warp = (look_up(a, x, z) for a in (wall_, bom_, web_, cay_, across_, pass_, inside_, warp_))
        fine = noise(x * 34, z * 34, 0, 266); mid = noise(x * 14, z * 14, 0, 267)
        # Lagoon: turquoise over white sand, deeper blue in its holes
        c = paint(colour(x, (0.180, 0.620, 0.640)), (0.090, 0.420, 0.560), smooth(0.0, 0.45, warp + 0.2 * mid))
        c = paint(c, (0.430, 0.800, 0.740), smooth(0.05, 0.45, -warp + 0.15 * mid) * inside)
        # Coral: brown and olive, with flecks of violet, rose and ochre
        coral = np.clip(np.maximum.reduce([0.95 * wall, bom, 0.8 * web]) + 0.35 * fine * np.maximum(wall, bom), 0, 1)
        kinds = paint(colour(x, (0.400, 0.370, 0.220)), (0.520, 0.440, 0.270), smooth(-0.3, 0.4, mid))
        kinds = paint(kinds, (0.620, 0.360, 0.330), 0.85 * smooth(0.15, 0.4, noise(x * 19, z * 19, 0, 268)))
        kinds = paint(kinds, (0.450, 0.330, 0.520), 0.8 * smooth(0.2, 0.42, noise(x * 21, z * 21, 0, 269)))
        kinds = paint(kinds, (0.760, 0.600, 0.260), 0.8 * smooth(0.22, 0.45, noise(x * 23, z * 23, 0, 270)))
        # All of it a little under water
        kinds = kinds * 0.80 + np.array([0.02, 0.10, 0.10])
        c = c * (1 - coral)[:, None] + kinds * coral[:, None]
        # A pale edge of sand around each
        halo = smooth(0.05, 0.35, np.maximum(bom, web)) * (1 - smooth(0.35, 0.7, np.maximum(bom, web)))
        c = paint(c, (0.520, 0.830, 0.760), 0.6 * halo)
        deep = np.maximum(smooth(0.02, 0.20, across + 0.06 * warp), 0.85 * passage)
        c = paint(c, (0.045, 0.190, 0.400), deep)
        # Surf along the wall
        surf = np.exp(-((across - 0.050 + 0.05 * warp) / 0.022) ** 2) * (1 - passage) * smooth(-0.25, 0.15, fine + 0.3 * mid)
        c = paint(c, (0.930, 0.970, 0.970), 0.95 * surf)
        # The cay: a ring of pale shallows, sand, and green in its middle
        c = paint(c, (0.560, 0.860, 0.770), smooth(2.1, 1.25, cay))
        c = paint(c, (0.930, 0.970, 0.960), 0.7 * np.exp(-((cay - 1.12) / 0.07) ** 2))
        sand = smooth(1.08, 0.98, cay); c = paint(c, (0.900, 0.840, 0.690), sand)
        green = smooth(0.66, 0.50, cay + 0.2 * mid); c = paint(c, (0.300, 0.420, 0.180), green)
        kind = mix(0.32, 0.5, sand); kind = mix(kind, 1.0, green)
        gloss = 0.16 * (1 - sand) * (1 - 0.7 * surf)
        return c, kind.astype(np.float32), gloss.astype(np.float32)

    rng = np.random.default_rng(37)
    plants = []
    for i in range(15):
        a, d = i * 2.4, 0.56 * np.sqrt((i + 0.5) / 15)
        px, pz = 0.40 + 0.150 * d * np.cos(a), -0.20 + 0.075 * d * np.sin(a)
        plants.append((PALM if i % 3 else BUSH, float(px), float(look_up(height, np.array([px]), np.array([pz]))[0]), float(pz), 0.115 if i % 3 else 0.014))
    return Solid(height, carve, surface, lambda px, pz: np.minimum(smooth(1.02, 0.80, np.hypot(px, pz) + 0.14 * look_up(warp_, px, pz)) * (0.25 + 0.75 * smooth(0.16, 0.02, look_up(across_, px, pz))) * 0.97, 0.97) + 0.03 * smooth(1.2, 1.0, look_up(cay_, px, pz)), plants=plants, radius=0.86, look=(-0.20, 0.0), wall=(1.0, 1.0))


MODELS = {
    "Uluru": uluru,
    "Grand Mesa": grand_mesa,
    "Barringer Crater": barringer_crater,
    "Mount Kailash": mount_kailash,
    "Rock of Gibraltar": rock_of_gibraltar,
    "Mount Fuji": mount_fuji,
    "Krakatoa": krakatoa,
    "Sri Pada": sri_pada,
    "Cerro de Potosi": cerro_de_potosi,
    "Mount Sinai": mount_sinai,
    "El Dorado": el_dorado,
    "Fountain of Youth": fountain_of_youth,
    "Old Faithful": old_faithful,
    "Great Barrier Reef": great_barrier_reef,
}
