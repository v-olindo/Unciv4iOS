"""The natural wonders. x goes east, y up, z south, towards the player; the corner of the hexagon is at 1. What each is modelled after: docs/ios-port/Natural-wonders.md."""
import numpy as np
from scipy import ndimage

from sculpt import (Solid, cells, colour, erode, fractal, grid, look_up, mix, noise, paint, ridged, settle, smooth)

# Plants and stones, numbered as in Landmarks.kt
PINE, COLD_PINE, ASPEN, GOLDEN_ASPEN, OAK, JUNGLE, BUSH, DESERT_OAK, SPINIFEX, PALM, CHERRY, BOULDER, REED, MEADOW = range(14)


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
    plants = strew(rng, 60, lambda px, pz: smooth(0.985, 1.0, look_up(r_, px, pz)) * smooth(1.30, 1.02, look_up(r_, px, pz)), (0.014, 0.036), [BOULDER], height, 0.03)
    plants += strew(rng, 150, lambda px, pz: np.maximum(smooth(1.05, 1.2, look_up(r_, px, pz)), 0.5 * smooth(0.55, 0.4, look_up(r_, px, pz))) * rim(px, pz, 0.8, 0.98), (0.009, 0.015), [BUSH, SPINIFEX], height, 0.03)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.74, 1.04), smooth(1.25, 1.1, look_up(r_, px, pz))), plants=plants, radius=0.84, look=(-0.35, 0.0), wall=(1.6, 0.9))


def mount_kailash():
    x, z = grid()
    beds = 0.034                    # how thick the beds of rock are
    def peak(x, z):
        """The four faces, 0 at their foot and 1 at the top"""
        d = rounded_square(x + 0.02, z + 0.08, 0.560, 4.5, 0.30)
        return 1 - d + 0.10 * fractal(x * 3.5, z * 3.5, 0, 101, 4)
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

    def bed(x, y, z): 
        at = y / beds + 0.30 * noise(x * 2.2, 0, z * 2.2, 105) + 0.35 * x
        return at + 0.42 * np.sin(at * 1.3 + 1) + 0.16 * noise(x * 14, z * 14, 0, 112)

    def carve(x, y, z):
        up = smooth(0.0, 0.08, look_up(p_, x, z)) * smooth(1.34, 1.12, y)
        at = bed(x, y, z)
        # Each bed ends in a small cliff with a ledge above it, here thick and there thin
        ledge = (at - np.floor(at)) - 0.5
        strong = 0.12 + 0.88 * smooth(-0.15, 0.35, noise(x * 6, np.floor(at) * 1.7, z * 6, 106))
        low = smooth(0.10, 0.18, y) * (1 - up) * smooth(0.10, 0.35, noise(x * 3, 0, z * 3, 107))
        return (0.021 * ledge * strong + 0.012 * noise(x * 19, y * 9, z * 19, 108) + 0.006 * noise(x * 45, y * 20, z * 45, 113)) * up + (0.012 * ledge + 0.008 * noise(x * 18, y * 9, z * 18, 109)) * low

    def surface(p, n):
        x, y, z = p.T
        up = smooth(-0.02, 0.05, look_up(p_, x, z))
        at = bed(x, y, z)
        fine = noise(x * 26, y * 26, z * 26, 110)
        patch = fractal(x * 4, y * 4, z * 4, 111, 3)
        # Bare brown slopes, darker where rock comes out of them
        c = paint(colour(x, (0.485, 0.415, 0.330)), (0.385, 0.335, 0.285), smooth(-0.1, 0.4, patch))
        c = paint(c, (0.330, 0.290, 0.270), 0.8 * smooth(0.80, 0.58, n[:, 1]) * smooth(0.06, 0.14, y))
        c = paint(c, (0.505, 0.470, 0.300), 0.6 * smooth(0.10, 0.03, y))
        kind = 0.16 * smooth(0.72, 0.9, n[:, 1]) * (1 - up)
        # The mountain itself: dark grey conglomerate
        rock = paint(colour(x, (0.315, 0.300, 0.315)), (0.430, 0.405, 0.395), smooth(-0.3, 0.5, np.sin(np.floor(at) * 12.9) * 0.5 + 0.5 * fine))
        c = c * (1 - up)[:, None] + rock * up[:, None]
        # Snow lies on every ledge and all over the dome; the steep steps between stay dark
        lying = n[:, 1] + 0.16 * patch + 0.10 * fine
        snow = up * np.maximum(smooth(0.50, 0.62, lying + 0.10 * noise(x * 7, y * 7, z * 7, 114)), smooth(0.98, 1.22, y + 0.20 * patch))
        gully = np.exp(-(np.abs(x + 0.055 + 0.10 * (z + 0.06)) / 0.020) ** 2) * smooth(0.0, 0.05, z) * up
        snow = np.maximum(snow, 0.9 * gully)
        # Old snow in the hollows of the shoulders
        snow = np.maximum(snow, (1 - up) * smooth(0.21, 0.33, y + 0.14 * patch) * smooth(0.62, 0.85, n[:, 1]))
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
    front = top * (0.76 * gentle ** 1.25 + 0.24 * smooth(0.42, 0.95, gentle)) + 0.028 * fractal(x * 7, z * 7, 0, 123, 3) * smooth(0, 0.25, gentle) * smooth(1, 0.8, gentle)
    # Behind the ridge a wall falls to slopes of blown sand
    behind = -south
    back = np.maximum(top * smooth(0.13, 0.015, behind + 0.02 * noise(x * 12, z * 4, 0, 124)), 0.27 * np.clip(1 - behind / 0.40, 0, 1) ** 1.2 * smooth(-0.70, -0.5, x) * smooth(0.6, 0.3, x))
    height = np.where(south > 0, front, back)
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
        green = smooth(0.40, 0.55, n[:, 1] + 0.20 * patch + 0.08 * fine - 0.16 * smooth(0.25, 0.45, y)) * smooth(-0.71, -0.68, x)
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
    plants = strew(rng, 300, lambda px, pz: wild(px, pz) * smooth(-0.35, 0.15, noise(px * 6, pz * 6, 0, 138)), (0.012, 0.022), [BUSH], height, 0.022)
    plants += strew(rng, 90, lambda px, pz: wild(px, pz) * smooth(0.30, 0.10, look_up(height, px, pz)) * smooth(-0.1, 0.3, noise(px * 5, pz * 5, 0, 139)), (0.050, 0.075), [DESERT_OAK], height, 0.035)
    plants += strew(rng, 22, lambda px, pz: smooth(0.16, 0.08, look_up(height, px, pz)) * smooth(-0.70, -0.76, px) * rim(px, pz, 0.85, 1.0), (0.018, 0.040), [BOULDER], height, 0.03)
    return Solid(height, carve, surface, lambda px, pz: np.maximum(rim(px, pz, 0.70, 0.90), smooth(0.02, 0.05, look_up(height, px, pz))), plants=plants, radius=0.86, look=(-0.85, 0.0), wall=(0.9, 1.5))


MODELS = {
    "Uluru": uluru,
    "Grand Mesa": grand_mesa,
    "Barringer Crater": barringer_crater,
    "Mount Kailash": mount_kailash,
    "Rock of Gibraltar": rock_of_gibraltar,
}
