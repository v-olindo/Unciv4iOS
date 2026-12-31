"""Paints the texture atlas of everything built: horizontal strips that repeat sideways.

Each strip is painted large, as colour plus height. Height gives it soft shading in the grooves and light on upper edges, then it is scaled
down. Alpha is gloss: 0 matt, 1 glass. Walls and most roofs are kept pale, because each house multiplies them with a colour of its own.
Everything is computed here; no photographs or other people's textures.
"""
import numpy as np
from scipy import ndimage

WIDTH = 512
SCALE = 6          # painted this much larger
BAYS = 16          # storeys have a window or door every WIDTH / BAYS pixels
STOREY = 32


class Strip:
    def __init__(self, height, seed, color=(0.8, 0.8, 0.8)):
        self.h, self.w = height * SCALE, WIDTH * SCALE
        self.rng = np.random.default_rng(seed)
        self.rgb = np.empty((self.h, self.w, 3), np.float32)
        self.rgb[:] = color
        self.z = np.zeros((self.h, self.w), np.float32)      # height, in final pixels
        self.gloss = np.zeros((self.h, self.w), np.float32)
        self.px = height
        # Coordinates in final pixels; y runs upwards
        self.x = (np.arange(self.w) + 0.5) / SCALE
        self.y = height - (np.arange(self.h) + 0.5) / SCALE
        self.X, self.Y = np.meshgrid(self.x, self.y)

    def noise(self, across, along, octaves=3):
        """Smooth noise around 0, about -1..1, with features so many pixels wide; repeats sideways"""
        total = np.zeros((self.h, self.w), np.float32)
        weight, total_weight = 1.0, 0.0
        for _ in range(octaves):
            nx = max(1, int(round(WIDTH / across)))
            ny = max(2, int(np.ceil(self.px / along)) + 3)
            grid = self.rng.uniform(-1, 1, (ny, nx)).astype(np.float32)
            gx = self.x / WIDTH * nx
            gy = self.y / along + self.rng.uniform(0, 1)
            total += weight * ndimage.map_coordinates(np.concatenate([grid] * 3, 1), np.meshgrid(gy, gx + nx, indexing="ij"), order=3, mode="nearest")
            total_weight += weight
            weight *= 0.55
            across, along = max(across / 2, 1.0), max(along / 2, 1.0)
        return total / total_weight * 1.6

    def rect(self, x0, x1, y0, y1):
        """Mask, wrapping sideways"""
        xs = (self.x - x0) % WIDTH < (x1 - x0)
        ys = (self.y >= y0) & (self.y < y1)
        return ys[:, None] & xs[None, :]

    def arch(self, x0, x1, y0, y1):
        """Opening with a round top"""
        r = (x1 - x0) / 2
        cx = (x0 + x1) / 2
        dx = (self.X - cx + WIDTH / 2) % WIDTH - WIDTH / 2
        return (np.abs(dx) < r) & (self.Y >= y0) & ((self.Y < y1 - r) | (dx ** 2 + (self.Y - (y1 - r)) ** 2 < r * r))

    def paint(self, mask, color, z=None, gloss=None):
        self.rgb[mask] = color
        if z is not None: self.z[mask] = z
        if gloss is not None: self.gloss[mask] = gloss

    def tint(self, amount):
        self.rgb *= (1 + amount)[..., None]

    def towards(self, color, amount):
        amount = np.clip(amount, 0, 1)[..., None]
        self.rgb = self.rgb * (1 - amount) + np.array(color, np.float32) * amount

    def finish(self, relief=0.25, cavity=0.5):
        """Shade by height and scale down"""
        z = self.z
        pad = 24
        wide = np.pad(np.pad(z, ((0, 0), (pad, pad)), "wrap"), ((pad, pad), (0, 0)), "edge")
        soft = ndimage.gaussian_filter(wide, 1.3 * SCALE)[pad:-pad, pad:-pad]
        near = ndimage.gaussian_filter(wide, 0.35 * SCALE)
        slope_y = np.gradient(near, axis=0)[pad:-pad, pad:-pad] * SCALE     # positive where it faces up
        slope_x = np.gradient(near, axis=1)[pad:-pad, pad:-pad] * SCALE     # positive where it faces left, towards the sun
        light = 1 + relief * np.clip(slope_y * 0.7 + slope_x * 0.5, -1.2, 1.2) + cavity * np.clip((z - soft) * 0.5, -0.8, 0.35)
        rgb = np.clip(self.rgb * light[..., None], 0, 1)
        out = np.concatenate([rgb, self.gloss[..., None]], 2)
        out = out.reshape(self.px, SCALE, WIDTH, SCALE, 4).mean((1, 3))
        # What scaling down softens
        blurred = np.stack([ndimage.gaussian_filter(out[..., k], 1.0, mode=("nearest", "wrap")) for k in range(3)], 2)
        out[..., :3] = np.clip(out[..., :3] + 0.45 * (out[..., :3] - blurred), 0, 1)
        return out


# --- plain materials ---

def weather(s, blotch=0.06, streaks=0.05, foot=0.10):
    """Stains, rain streaks and a dirty foot"""
    s.tint(s.noise(40, 20, 4) * blotch)
    # Broad and few: thin ones side by side look like boards
    s.tint(np.minimum(0, s.noise(9, 46, 2) + 0.15) * streaks)
    s.tint(-foot * np.clip(1 - s.Y / (s.px * 0.35), 0, 1) * (1 + 0.6 * s.noise(12, 8, 2)))


def courses(s, rows, length, jitter, gap, tone, seam=(0.55, 0.52, 0.47), bulge=0.4, uneven=0.0):
    """Masonry: rows of blocks with random lengths and tones"""
    edges = np.linspace(0, s.px, rows + 1)
    if uneven: edges[1:-1] += s.rng.uniform(-uneven, uneven, rows - 1) * s.px / rows
    base = s.rgb.copy()
    s.paint(np.ones_like(s.z, bool), base * np.array(seam, np.float32) if False else 0, 0)
    s.rgb = base * np.array(seam, np.float32)
    s.z[:] = 0
    for row in range(rows):
        count = max(2, int(round(WIDTH / length)))
        cuts = np.arange(count) * WIDTH / count + (row % 2) * WIDTH / count / 2 + s.rng.uniform(-jitter, jitter, count) * length
        cuts = np.sort(cuts)
        for i in range(count):
            x0, x1 = cuts[i], cuts[(i + 1) % count] + (WIDTH if i == count - 1 else 0)
            m = s.rect(x0 + gap / 2, x1 - gap / 2, edges[row] + gap / 2, edges[row + 1] - gap / 2)
            f = 1 + s.rng.normal(0, tone)
            warm = s.rng.normal(0, tone * 0.35)
            s.rgb[m] = base[m] * np.array([f * (1 + warm), f, f * (1 - warm)], np.float32)
            s.z[m] = bulge * s.rng.uniform(0.7, 1.3)


def plaster(h=32):
    s = Strip(h, 1, (0.90, 0.88, 0.84))
    s.z += s.noise(6, 6, 3) * 0.10
    weather(s, 0.07, 0.07, 0.12)
    return s.finish()


def ashlar(h=48):
    s = Strip(h, 2, (0.84, 0.82, 0.77))
    courses(s, 6, 15, 0.18, 0.9, 0.075)
    s.z += s.noise(3, 3, 2) * 0.12
    weather(s, 0.07, 0.08, 0.10)
    return s.finish()


def rubble(h=48):
    s = Strip(h, 3, (0.78, 0.76, 0.71))
    courses(s, 9, 8, 0.38, 1.1, 0.14, bulge=0.7, uneven=0.25)
    s.z += s.noise(3, 3, 2) * 0.25
    weather(s, 0.10, 0.05, 0.12)
    return s.finish()


def marble(h=32):
    s = Strip(h, 4, (0.93, 0.92, 0.88))
    courses(s, 3, 26, 0.05, 0.6, 0.02, seam=(0.80, 0.78, 0.74), bulge=0.15)
    vein = np.abs(s.noise(26, 14, 4))
    s.tint(-0.10 * np.clip(1 - vein * 7, 0, 1))
    weather(s, 0.04, 0.07, 0.08)
    s.gloss[:] = 0.12
    return s.finish()


def rock(h=48):
    """Natural stone with clefts and ledges"""
    s = Strip(h, 14, (0.80, 0.78, 0.74))
    a, b = s.noise(26, 16, 4), s.noise(11, 20, 4)
    s.z += 2.2 * a + 1.6 * np.abs(b) + 0.5 * s.noise(3, 3, 3)
    s.tint(0.12 * a - 0.34 * np.clip(1 - np.abs(b) * 6, 0, 1) - 0.18 * np.clip(1 - np.abs(s.noise(40, 7, 3)) * 7, 0, 1))
    s.towards((0.56, 0.60, 0.42), np.clip(s.noise(18, 14, 3) * 1.4 - 0.75, 0, 0.6))
    return s.finish(relief=0.45, cavity=0.45)


def brick(h=32):
    s = Strip(h, 5, (0.80, 0.76, 0.72))
    courses(s, 10, 7, 0.02, 0.75, 0.11, seam=(0.98, 1.02, 1.05), bulge=0.3)
    weather(s, 0.09, 0.05, 0.12)
    return s.finish(relief=0.2, cavity=0.25)


def mudbrick(h=32):
    s = Strip(h, 6, (0.84, 0.80, 0.74))
    courses(s, 7, 11, 0.10, 0.8, 0.05, seam=(0.80, 0.78, 0.74), bulge=0.25)
    # Mostly plastered over with mud, which has fallen off in places
    cover = np.clip(s.noise(26, 14, 3) * 3 + 0.9, 0, 1)
    s.towards((0.86, 0.82, 0.76), cover)
    s.z = s.z * (1 - cover) + cover * 0.45 + s.noise(5, 4, 3) * 0.14
    weather(s, 0.07, 0.08, 0.14)
    return s.finish()


def planks(h=32):
    s = Strip(h, 7, (0.80, 0.77, 0.73))
    x = 0.0
    while x < WIDTH - 3:
        w = s.rng.uniform(4, 6.5)
        if x + w > WIDTH - 4: w = WIDTH - x
        m = s.rect(x + 0.35, x + w - 0.35, 0, h)
        s.rgb[m] *= 1 + s.rng.normal(0, 0.10)
        s.z[m] = 0.5
        x += w
    s.rgb[s.z == 0] *= 0.42
    s.tint(s.noise(1.6, 26, 2) * 0.10)
    weather(s, 0.06, 0.05, 0.14)
    return s.finish()


def concrete(h=32):
    s = Strip(h, 8, (0.78, 0.78, 0.76))
    for i in range(0, WIDTH, 32): s.z[s.rect(i, i + 0.7, 0, h)] = -0.5
    s.z[s.rect(0, WIDTH, h - 0.7, h)] = -0.5
    weather(s, 0.05, 0.09, 0.06)
    return s.finish()


def corrugated(h=32):
    s = Strip(h, 9, (0.80, 0.81, 0.82))
    s.z += 0.8 * np.cos(s.X * 2 * np.pi / 4)
    rust = np.clip(s.noise(30, 12, 4) * 1.6 - 0.35, 0, 1)
    s.towards((0.62, 0.44, 0.34), rust * 0.8)
    s.z[s.rect(0, WIDTH, h - 1, h)] = -0.6
    s.gloss[:] = 0.25 * (1 - rust)
    return s.finish()


def steel(h=16):
    s = Strip(h, 10, (0.82, 0.83, 0.85))
    s.z[(s.Y < 2) | (s.Y > h - 2)] = 0.7
    for i in range(0, WIDTH, 4): s.z[s.rect(i + 1.5, i + 2.5, h / 2 - 0.5, h / 2 + 0.5)] = 0.6
    s.tint(s.noise(20, 8, 3) * 0.08)
    s.gloss[:] = 0.35
    return s.finish()


def metal(h=16):
    """Gilding, bronze, copper: the colour comes from the model"""
    s = Strip(h, 11, (0.92, 0.92, 0.92))
    s.tint(s.noise(18, 8, 4) * 0.08)
    s.gloss[:] = 0.8
    return s.finish()


def flutes(h=16):
    """Columns; read across, the flutes are upright"""
    s = Strip(h, 12, (0.93, 0.91, 0.87))
    s.z += 0.9 * np.abs(np.sin(s.X * np.pi / 4))
    s.tint(s.noise(14, 10, 3) * 0.05)
    return s.finish(relief=0.3, cavity=0.9)


def wattle(h=32):
    s = Strip(h, 13, (0.80, 0.74, 0.62))
    band = np.floor(s.Y / 2.2)
    s.z += 0.7 * np.sin(s.X * 2 * np.pi / 16 + band * np.pi) * 0.5 + 0.5 * np.abs(np.sin(s.Y * np.pi / 2.2))
    s.tint(s.noise(5, 1.5, 2) * 0.16)
    for i in range(0, WIDTH, 16): s.paint(s.rect(i, i + 1.6, 0, h), (0.52, 0.42, 0.30), 1.4)
    weather(s, 0.06, 0.05, 0.16)
    return s.finish(relief=0.35)


# --- storeys, with a window or door in every bay ---

GLASS = (0.17, 0.20, 0.23)
DARK = (0.13, 0.10, 0.08)


def window(s, cx, y0, y1, half, frame=None, frame_width=0.9, sill=None, glass=DARK, gloss=0.0, arched=False, depth=-1.5):
    if frame is not None:
        m = s.arch(cx - half - frame_width, cx + half + frame_width, y0 - 0.2, y1 + frame_width) if arched else s.rect(cx - half - frame_width, cx + half + frame_width, y0 - frame_width * 0.4, y1 + frame_width)
        s.paint(m, frame, 0.7)
    m = s.arch(cx - half, cx + half, y0, y1) if arched else s.rect(cx - half, cx + half, y0, y1)
    s.paint(m, glass, depth, gloss)
    if gloss > 0:
        s.rgb[m] *= (0.75 + 0.65 * np.clip((s.Y - y0) / (y1 - y0), 0, 1))[m][:, None]
    if sill is not None: s.paint(s.rect(cx - half - 1.3, cx + half + 1.3, y0 - 1.6, y0 - 0.2), sill, 1.4)


def roman_upper():
    s = Strip(STOREY, 20, (0.91, 0.89, 0.85))
    s.z += s.noise(7, 6, 3) * 0.12
    weather(s, 0.08, 0.10, 0.0)
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = (i + 0.5) * bay
        kind = s.rng.integers(0, 6)
        if kind == 5: continue
        half = s.rng.uniform(3.0, 4.2)
        y0, y1 = 10, s.rng.uniform(21, 24)
        window(s, c, y0, y1, half, frame=(0.60, 0.47, 0.36) if kind < 3 else None, sill=(0.80, 0.74, 0.66))
        if kind in (1, 2, 4):  # shutters, open to the sides
            colour = [(0.42, 0.29, 0.19), (0.30, 0.38, 0.34), (0.47, 0.24, 0.17)][s.rng.integers(0, 3)]
            for side in (-1, 1): s.paint(s.rect(c + side * (half + 1.6) - 1.5, c + side * (half + 1.6) + 1.5, y0, y1), colour, 0.9)
        if kind == 3:  # balcony
            s.paint(s.rect(c - 7, c + 7, 8, 10), (0.44, 0.31, 0.20), 2.0)
            for k in range(-3, 4): s.paint(s.rect(c + k * 2.1 - 0.4, c + k * 2.1 + 0.4, 10, 15), (0.46, 0.33, 0.22), 1.6)
            s.paint(s.rect(c - 7, c + 7, 14.4, 15.6), (0.46, 0.33, 0.22), 1.8)
    s.paint(s.rect(0, WIDTH, 0, 2.2), (0.80, 0.76, 0.70), 1.3)      # string course
    return s.finish()


def roman_ground():
    s = Strip(STOREY, 21, (0.90, 0.88, 0.83))
    s.z += s.noise(7, 6, 3) * 0.12
    dado = s.rect(0, WIDTH, 0, 9)
    s.rgb[dado] *= np.array((0.74, 0.46, 0.38), np.float32)
    s.paint(s.rect(0, WIDTH, 9, 10), (0.86, 0.80, 0.70), 0.5)
    weather(s, 0.08, 0.08, 0.22)
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = (i + 0.5) * bay
        kind = [0, 1, 0, 2, 3, 0, 1, 2][i % 8]
        if kind == 0:  # shop: wide opening with goods and an awning
            window(s, c, 0, 21, 9, frame=(0.55, 0.42, 0.31), depth=-2.5)
            for k in range(4): s.paint(s.rect(c - 8 + k * 4.2, c - 5 + k * 4.2, 0, s.rng.uniform(4, 8)), s.rng.uniform((0.45, 0.3, 0.15), (0.8, 0.6, 0.4)), -0.5)
            a, b = [((0.80, 0.72, 0.58), (0.62, 0.22, 0.15)), ((0.84, 0.78, 0.66), (0.28, 0.40, 0.46)), ((0.80, 0.60, 0.30), (0.86, 0.80, 0.68))][s.rng.integers(0, 3)]
            for k in range(7): s.paint(s.rect(c - 10.5 + k * 3, c - 7.5 + k * 3, 20 - 0.6 * (k % 2), 26), a if k % 2 else b, 2.6)
        elif kind == 1:  # arch
            window(s, c, 0, 24, 7.5, frame=(0.76, 0.70, 0.62), arched=True, depth=-2.5)
        elif kind == 2:  # door
            window(s, c, 0, 20, 4.4, frame=(0.78, 0.72, 0.62), glass=(0.36, 0.24, 0.15), depth=-1.0)
            s.paint(s.rect(c - 0.3, c + 0.3, 0, 20), (0.16, 0.10, 0.07), -1.6)
        else:
            window(s, c, 13, 21, 3, frame=(0.70, 0.60, 0.50), sill=(0.80, 0.74, 0.66))
    return s.finish()


def mud_upper(ground=False):
    s = Strip(STOREY, 23 if ground else 22, (0.87, 0.83, 0.77))
    s.z += s.noise(6, 5, 3) * 0.22
    weather(s, 0.11, 0.08, 0.26 if ground else 0.04)
    # Where the plaster has come off, the bricks show
    bare = np.clip((s.noise(26, 12, 3) - 0.42) * 6, 0, 1)
    s.towards((0.66, 0.53, 0.40), bare * (0.75 + 0.25 * (np.minimum(s.Y % 3, (s.X + 3 * (np.floor(s.Y / 3) % 2)) % 6) > 0.7)))
    s.z -= bare * 0.5
    beam = (0.36, 0.25, 0.16)
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = (i + 0.5) * bay + s.rng.uniform(-3, 3)
        if ground:
            if i % 2 == 0:  # doorway under a lintel
                window(s, c, 0, 20, 4.8, frame=(0.96, 0.92, 0.84), glass=(0.31, 0.20, 0.13) if i % 4 else DARK, frame_width=1.3, depth=-2)
                s.paint(s.rect(c - 7.5, c + 7.5, 20.5, 23), beam, 1.6)
                if i % 4: s.paint(s.rect(c - 0.4, c + 0.4, 0, 20), (0.15, 0.10, 0.07), -2.2)
            else:
                window(s, c, 11.5, 19.5, 3.4, frame=(0.96, 0.92, 0.84), frame_width=1.2, depth=-1.8)
                for side in (-1, 1): s.paint(s.rect(c + side * 6.2 - 1.6, c + side * 6.2 + 1.6, 11, 20), [(0.44, 0.31, 0.20), (0.34, 0.42, 0.40)][i // 2 % 2], 0.9)
                s.paint(s.rect(c - 5.5, c + 5.5, 20.5, 22.3), beam, 1.4)
        else:
            if i % 4 != 3:
                window(s, c, 10.5, s.rng.uniform(19, 22), s.rng.uniform(3.0, 3.9), frame=(0.92, 0.90, 0.86) if i % 4 == 1 else None, depth=-1.8)
    if not ground:  # ends of the roof beams
        for x in np.arange(3, WIDTH, 8): s.paint(s.rect(x, x + 2, 26, 28.4), (0.38, 0.27, 0.18), 2.2)
    return s.finish()


def timbered_upper():
    s = Strip(STOREY, 24, (0.92, 0.89, 0.82))
    weather(s, 0.07, 0.05, 0.0)
    beam = (0.27, 0.19, 0.13)
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = i * bay
        s.paint(s.rect(c - 1.5, c + 1.5, 0, STOREY), beam, 1.2)
        kind = s.rng.integers(0, 4)
        if kind == 0:  # braces like an x
            for sign in (-1, 1):
                d = np.abs((s.X - c) - (bay / 2 + sign * (s.Y - 16) * 0.75))
                s.paint((d < 1.5) & s.rect(c, c + bay, 0, STOREY), beam, 1.1)
        elif kind == 1:
            d = np.abs((s.X - c) - s.Y * 0.9)
            s.paint((d < 1.5) & s.rect(c, c + bay, 0, STOREY), beam, 1.1)
        else:
            window(s, c + bay / 2, 11, 23, 6, frame=beam, glass=(0.22, 0.22, 0.20), gloss=0.35)
            s.paint(s.rect(c + bay / 2 - 0.5, c + bay / 2 + 0.5, 11, 23), beam, 0)
            s.paint(s.rect(c + bay / 2 - 6, c + bay / 2 + 6, 16.5, 17.5), beam, 0)
    for y in (0, STOREY - 2.6): s.paint(s.rect(0, WIDTH, y, y + 2.6), beam, 1.8)
    s.tint(s.noise(3, 3, 2) * 0.05)
    return s.finish()


def timbered_ground():
    s = Strip(STOREY, 25, (0.76, 0.73, 0.68))
    courses(s, 7, 9, 0.35, 1.0, 0.11, bulge=0.6, uneven=0.2)
    weather(s, 0.08, 0.05, 0.2)
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = (i + 0.5) * bay
        if i % 4 == 0: window(s, c, 0, 20, 4.8, frame=(0.62, 0.58, 0.52), glass=(0.33, 0.21, 0.13), arched=True, depth=-1.4)
        elif i % 4 == 2: window(s, c, 0, 21, 8, frame=(0.30, 0.21, 0.14), depth=-2.4)
        else: window(s, c, 11, 20, 4, frame=(0.32, 0.23, 0.15), glass=(0.22, 0.22, 0.20), gloss=0.3)
    s.paint(s.rect(0, WIDTH, STOREY - 2.4, STOREY), (0.27, 0.19, 0.13), 2)
    return s.finish()


def logs():
    s = Strip(STOREY, 26, (0.78, 0.72, 0.64))
    s.z += 1.4 * np.sqrt(np.clip(1 - ((s.Y % 4) / 2 - 1) ** 2, 0, 1))
    row = np.floor(s.Y / 4).astype(int)
    s.tint(s.rng.normal(0, 0.09, 12)[row])
    s.tint(s.noise(24, 1.2, 3) * 0.14)
    s.rgb[(s.Y % 4 < 0.6)] *= 0.55
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = (i + 0.5) * bay
        if i % 4 == 1: window(s, c, 0, 20, 4.6, frame=(0.46, 0.33, 0.22), glass=(0.30, 0.20, 0.13), depth=-0.6)
        elif i % 2 == 0: window(s, c, 12, 20, 3.4, frame=(0.88, 0.84, 0.76) if i % 4 else (0.62, 0.30, 0.20), depth=-1)
    weather(s, 0.05, 0.03, 0.12)
    return s.finish()


def asian_upper(ground=False):
    s = Strip(STOREY, 28 if ground else 27, (0.93, 0.91, 0.86))
    weather(s, 0.05, 0.05, 0.10)
    wood = (0.40, 0.20, 0.14)
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = i * bay
        s.paint(s.rect(c - 1.7, c + 1.7, 0, STOREY), wood, 1.6)
        mid = c + bay / 2
        if ground and i % 4 == 0:
            window(s, mid, 0, 22, 9, frame=wood, depth=-2.4)
            s.paint(s.rect(mid - 9, mid + 9, 15, 22), (0.24, 0.29, 0.40) if i % 8 else (0.60, 0.20, 0.15), -0.4)
        elif ground and i % 4 == 2:
            window(s, mid, 0, 22, 9, frame=wood, glass=(0.45, 0.28, 0.19), depth=-0.8)
            for k in range(-2, 3): s.paint(s.rect(mid + k * 3.6 - 0.35, mid + k * 3.6 + 0.35, 0, 22), (0.24, 0.13, 0.09), -1.2)
        elif i % 4 != 3:  # paper lattice
            y0 = 9 if not ground else 7
            window(s, mid, y0, 23, 9.5, frame=wood, glass=(0.80, 0.74, 0.60), depth=-0.8)
            for k in np.arange(-9.5, 9.6, 3.17): s.paint(s.rect(mid + k - 0.4, mid + k + 0.4, y0, 23), (0.34, 0.20, 0.14), -0.2)
            for y in np.arange(y0, 23, 4.6): s.paint(s.rect(mid - 9.5, mid + 9.5, y, y + 0.7), (0.34, 0.20, 0.14), -0.2)
    s.paint(s.rect(0, WIDTH, STOREY - 4, STOREY), wood, 1.8)
    s.paint(s.rect(0, WIDTH, 0, 2), (0.52, 0.50, 0.47) if ground else wood, 1.6)
    return s.finish()


def brick_upper(ground=False):
    s = Strip(STOREY, 30 if ground else 29, (0.80, 0.76, 0.72))
    courses(s, 10, 6, 0.02, 0.6, 0.09, seam=(0.90, 0.94, 0.98), bulge=0.25)
    weather(s, 0.10, 0.08, 0.16 if ground else 0.05)
    trim = (0.98, 0.98, 0.96)
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = (i + 0.5) * bay
        if ground and i % 4 == 0:   # shop front
            window(s, c, 3, 21, 12, frame=(0.24, 0.32, 0.28) if i % 8 else (0.42, 0.18, 0.15), glass=GLASS, gloss=0.8, depth=-1)
            s.paint(s.rect(c - 13, c + 13, 21, 26), (0.24, 0.32, 0.28) if i % 8 else (0.42, 0.18, 0.15), 1.6)
            for k in (-4, 4): s.paint(s.rect(c + k - 0.5, c + k + 0.5, 3, 21), (0.8, 0.78, 0.72), 0)
        elif ground and i % 4 == 2:
            window(s, c, 0, 22, 4.2, frame=trim, glass=(0.20, 0.26, 0.24), depth=-0.8)
        else:
            window(s, c, 8, 24, 4.8, frame=trim, frame_width=1.2, sill=trim, glass=GLASS, gloss=0.7)
            s.paint(s.rect(c - 0.45, c + 0.45, 8, 24), trim, -0.6)
            s.paint(s.rect(c - 4.8, c + 4.8, 15.6, 16.6), trim, -0.6)
    if not ground: s.paint(s.rect(0, WIDTH, 0, 1.8), trim, 1.2)
    return s.finish(relief=0.2, cavity=0.35)


def stucco_upper(ground=False):
    s = Strip(STOREY, 32 if ground else 31, (0.92, 0.90, 0.86))
    if ground:
        for y in range(0, STOREY, 5): s.z[s.rect(0, WIDTH, y, y + 0.8)] = -0.9
    weather(s, 0.06, 0.09, 0.14 if ground else 0.03)
    trim = (0.98, 0.97, 0.94)
    bay = WIDTH / BAYS
    for i in range(BAYS):
        c = (i + 0.5) * bay
        if ground:
            window(s, c, 0, 24, 6.5 if i % 2 else 5, frame=trim, glass=(0.24, 0.17, 0.12) if i % 4 == 1 else DARK, arched=True, depth=-2)
        else:
            window(s, c, 6, 23, 4.2, frame=trim, frame_width=1.6, sill=trim, glass=GLASS, gloss=0.6)
            s.paint(s.rect(c - 0.4, c + 0.4, 6, 23), trim, -0.6)
            s.paint(s.rect(c - 7.2, c + 7.2, 25, 27), trim, 2.2)
            if i % 2:
                for side in (-1, 1): s.paint(s.rect(c + side * 7.2 - 1.5, c + side * 7.2 + 1.5, 6, 23), (0.34, 0.44, 0.40), 0.8)
    s.paint(s.rect(0, WIDTH, STOREY - 2.6, STOREY), trim, 2.2)
    return s.finish()


def curtain():
    """Glass front of a tower, three storeys high"""
    s = Strip(64, 33, (0.70, 0.76, 0.80))
    cell_x, cell_y = 8, 64 / 6
    sky = 0.62 + 0.38 * s.Y / 64
    s.rgb *= sky[..., None]
    col = np.floor(s.X / cell_x).astype(int)
    row = np.floor(s.Y / cell_y).astype(int)
    s.tint(s.rng.normal(0, 0.10, (7, WIDTH // cell_x + 1))[row, col])
    lit = s.rng.random((7, WIDTH // cell_x + 1))[row, col] > 0.94
    s.rgb[lit] = (0.92, 0.84, 0.62)
    s.gloss[:] = 1.0
    s.paint(s.X % cell_x < 1.0, (0.88, 0.89, 0.90), 0.9, 0.2)
    s.paint(s.Y % cell_y < 2.2, (0.80, 0.81, 0.82), 0.7, 0.2)
    return s.finish(relief=0.2, cavity=0.3)


def ribbon():
    """Concrete storey with a band of windows"""
    s = Strip(STOREY, 34, (0.84, 0.83, 0.80))
    weather(s, 0.05, 0.10, 0.0)
    band = s.rect(0, WIDTH, 11, 25)
    s.paint(band, GLASS, -1.4, 0.85)
    s.rgb[band] *= (0.8 + 0.7 * (s.Y[band] - 11) / 14)[:, None]
    for i in range(0, WIDTH, 8): s.paint(s.rect(i, i + (2.4 if i % 32 == 0 else 0.9), 11, 25), (0.86, 0.86, 0.84), 0, 0)
    return s.finish()


def arcade(h=48):
    """Row of arches on piers with half columns, as on theatres and aqueducts"""
    s = Strip(h, 35, (0.88, 0.85, 0.79))
    courses(s, 9, 11, 0.1, 0.6, 0.05, bulge=0.2)
    weather(s, 0.07, 0.10, 0.06)
    for i in range(BAYS):
        c = (i + 0.5) * 32
        window(s, c, 0, 35, 9, frame=(0.92, 0.89, 0.83), frame_width=2, glass=(0.12, 0.10, 0.09), arched=True, depth=-4)
        s.paint(s.rect(i * 32 - 2, i * 32 + 2, 0, 38), (0.93, 0.90, 0.84), 2)
        s.paint(s.rect(i * 32 - 3, i * 32 + 3, 36, 39), (0.95, 0.92, 0.86), 2.6)
    s.paint(s.rect(0, WIDTH, 40, 44), (0.92, 0.89, 0.83), 2.4)
    s.paint(s.rect(0, WIDTH, 44, 45), (0.60, 0.57, 0.52), 0)
    s.paint(s.rect(0, WIDTH, 45, 48), (0.95, 0.92, 0.87), 3)
    return s.finish()


def gothic(h=48):
    """Tall pointed windows between buttresses"""
    s = Strip(h, 36, (0.84, 0.82, 0.77))
    courses(s, 10, 9, 0.2, 0.7, 0.06, bulge=0.25)
    weather(s, 0.08, 0.10, 0.1)
    for i in range(BAYS):
        c = (i + 0.5) * 32
        dx = (s.X - c + WIDTH / 2) % WIDTH - WIDTH / 2
        def lancet(r, y0, spring): return (np.abs(dx) < r) & (s.Y > y0) & ((s.Y < spring) | (np.hypot(np.abs(dx) + r, (s.Y - spring)) < 2 * r))
        s.paint(lancet(8.5, 7, 26), (0.93, 0.91, 0.86), 1)
        s.paint(lancet(6.5, 9, 26), (0.18, 0.20, 0.27), -2, 0.5)
        for k in (-2.2, 2.2): s.paint(lancet(6.5, 9, 26) & (np.abs(dx - k) < 0.6), (0.80, 0.78, 0.73), -0.4, 0)
        s.paint(s.rect(i * 32 - 3, i * 32 + 3, 0, h - 5), (0.90, 0.88, 0.83), 3)
    s.paint(s.rect(0, WIDTH, h - 4, h), (0.93, 0.91, 0.86), 2.4)
    return s.finish()


# --- roofs: from the eaves (bottom) to the ridge ---

def tiles(h=48, seed=40, spacing=5.33, rows=8, colour=(0.90, 0.86, 0.82), spread=0.13, round_=1.5):
    """Channels of flat tiles between rows of half-round ones"""
    s = Strip(h, seed, colour)
    count = int(round(WIDTH / spacing))
    spacing = WIDTH / count
    col = np.floor(s.X / spacing).astype(int) % count
    row = np.clip(np.floor(s.Y / (h / rows)).astype(int), 0, rows - 1)
    tone = s.rng.normal(0, spread, (rows, count))[row, col]
    s.tint(tone)
    warm = s.rng.normal(0, spread * 0.35, (rows, count))[row, col]
    s.rgb *= np.stack([1 + warm, np.ones_like(warm), 1 - warm], 2)
    across = (s.X % spacing) / spacing
    cover = np.abs(across - 0.5) < 0.29
    s.z += np.where(cover, round_ * np.sqrt(np.clip(1 - ((across - 0.5) / 0.29) ** 2, 0, 1)), 0)
    s.rgb[~cover] *= 0.80
    down = (s.Y % (h / rows)) / (h / rows)
    s.z += (1 - down) * 0.9        # each tile lies on the one below it
    s.rgb[down > 0.86] *= 0.86
    s.tint(s.noise(50, 22, 4) * 0.10)
    s.tint(-np.clip(s.noise(22, 10, 3) - 0.5, 0, 1) * 0.30)     # lichen and soot
    return s.finish(relief=0.30, cavity=0.28)


def slates(h=48, seed=41, rows=11, length=6, colour=(0.80, 0.82, 0.86), spread=0.11, ragged=0.0):
    s = Strip(h, seed, colour)
    base = s.rgb.copy()
    count = int(WIDTH / length)
    for row in range(rows):
        y0, y1 = row * h / rows, (row + 1) * h / rows
        tone = s.rng.normal(0, spread, count)
        shift = s.rng.uniform(0, length)
        for i in range(count):
            low = y0 - s.rng.uniform(0, ragged)
            m = s.rect(i * WIDTH / count + shift + 0.3, (i + 1) * WIDTH / count + shift - 0.3, low + 0.4, y1)
            s.rgb[m] = base[m] * (1 + tone[i])
            s.z[m] = 0.9 * (1 - (s.Y[m] - y0) / (y1 - y0))
        s.rgb[s.rect(0, WIDTH, y0, y0 + 0.5)] *= 0.6
    s.tint(s.noise(46, 20, 4) * 0.12)
    return s.finish(relief=0.35, cavity=0.5)


def thatch(h=48):
    s = Strip(h, 43, (0.86, 0.80, 0.68))
    s.tint(s.noise(1.2, 26, 3) * 0.26)
    s.tint(s.noise(26, 14, 3) * 0.12)
    s.z += s.noise(1.4, 20, 2) * 0.35
    for y in (13, 26, 39):          # layers, cut a little unevenly
        edge = y + s.noise(7, 100, 2) * 1.3
        d = s.Y - edge
        s.tint(np.where((d < 0) & (d > -2.6), -0.34 * (1 + d / 2.6), 0) + np.where((d >= 0) & (d < 2), 0.10, 0))
    s.rgb[s.Y < 2.4] *= 0.62
    s.tint(np.where(s.Y > h - 5, 0.10, 0))
    return s.finish(relief=0.35, cavity=0.35)


def flat_roof(h=48):
    """Beaten earth with stains, mats and things left to dry"""
    s = Strip(h, 44, (0.88, 0.85, 0.79))
    s.tint(s.noise(24, 16, 4) * 0.10)
    s.tint(np.minimum(0, s.noise(9, 7, 3)) * 0.10)
    for i in range(16):
        x, y = s.rng.uniform(0, WIDTH), s.rng.uniform(6, h - 16)
        w, d = s.rng.uniform(5, 11), s.rng.uniform(4, 9)
        kind = i % 4
        color = [(0.62, 0.42, 0.30), (0.45, 0.52, 0.56), (0.78, 0.66, 0.42), (0.22, 0.18, 0.15)][kind]
        s.paint(s.rect(x, x + w, y, y + d), color, 0.4 if kind < 3 else -1)
        if kind < 3:
            for k in np.arange(0, d, 1.6): s.rgb[s.rect(x, x + w, y + k, y + k + 0.7)] *= 0.8
    return s.finish()


def sheet_metal(h=32):
    """Lead or copper in seamed sheets"""
    s = Strip(h, 45, (0.84, 0.86, 0.88))
    s.z += np.where(s.X % 8 < 1.1, 1.2, 0)
    s.z += np.where(s.Y % 16 < 0.8, 0.6, 0)
    s.tint(s.noise(30, 14, 4) * 0.10 + np.minimum(0, s.noise(2.5, 40, 2)) * 0.10)
    s.gloss[:] = 0.3
    return s.finish()


def felt(h=32):
    s = Strip(h, 46, (0.90, 0.88, 0.83))
    s.z += s.noise(14, 9, 3) * 0.5
    s.tint(s.noise(18, 10, 4) * 0.08)
    for y in (6, 22):
        s.paint(np.abs(s.Y - y - s.noise(16, 60, 2) * 0.8) < 0.7, (0.52, 0.42, 0.30), 0.9)
    return s.finish(relief=0.3)


# --- other ---

def foliage(h=32):
    s = Strip(h, 50, (0.60, 0.70, 0.42))
    n = s.noise(4, 4, 3)
    s.tint(n * 0.24)
    s.z += n * 0.8
    s.rgb *= np.stack([1 + 0.10 * s.noise(12, 12, 2), np.ones_like(n), 1 - 0.1 * s.noise(9, 9, 2)], 2)
    return s.finish(relief=0.35, cavity=0.4)


def cloth(h=16):
    s = Strip(h, 51, (0.95, 0.95, 0.94))
    s.z += 0.8 * np.sin(s.X * 2 * np.pi / 12.8 + s.noise(20, 20, 2)) * 0.6
    s.tint(s.noise(10, 10, 3) * 0.05)
    return s.finish(relief=0.3)


def awning(h=16):
    s = Strip(h, 52, (0.95, 0.94, 0.90))
    s.rgb[(s.X % 8) < 4] *= np.array((0.74, 0.30, 0.24), np.float32)
    s.tint(s.noise(14, 9, 3) * 0.07)
    s.rgb[s.Y < 2] *= 0.75
    return s.finish()


def pool(h=16):
    s = Strip(h, 53, (0.36, 0.60, 0.66))
    s.tint(s.noise(9, 4, 3) * 0.14)
    s.gloss[:] = 1
    return s.finish()


# --- on the ground, seen from above ---

def cobbles(h=48):
    s = Strip(h, 60, (0.84, 0.80, 0.72))
    courses(s, 8, 6.4, 0.3, 0.8, 0.07, seam=(0.80, 0.77, 0.71), bulge=0.4, uneven=0.12)
    s.tint(s.noise(40, 24, 4) * 0.10)
    s.towards((0.76, 0.67, 0.52), np.clip(s.noise(30, 20, 3) * 1.2 - 0.1, 0, 0.8))
    return s.finish(relief=0.25, cavity=0.35)


def paving(h=48):
    s = Strip(h, 61, (0.86, 0.83, 0.76))
    courses(s, 6, 10, 0.06, 0.8, 0.055, seam=(0.72, 0.68, 0.62), bulge=0.3)
    s.tint(s.noise(44, 26, 4) * 0.09)
    return s.finish(relief=0.2, cavity=0.35)


def dirt(h=48):
    s = Strip(h, 62, (0.72, 0.62, 0.47))
    s.tint(s.noise(24, 18, 4) * 0.12)
    s.z += s.noise(4, 4, 3) * 0.3
    m = s.rng.random((h * 2, WIDTH * 2)) > 0.992
    stones = ndimage.zoom(m.astype(np.float32), SCALE / 2, order=0) > 0.5
    s.paint(stones, (0.78, 0.72, 0.62), 0.8)
    return s.finish()


def road(h=48):
    """Dirt road lengthways, with two wheel ruts"""
    s = Strip(h, 63, (0.74, 0.65, 0.50))
    wander = s.noise(60, 200, 2) * 1.5
    for c in (16, 32):
        rut = np.exp(-((s.Y - c - wander) / 3.2) ** 2)
        s.tint(-0.20 * rut)
        s.z -= rut * 0.9
    s.tint(s.noise(14, 6, 4) * 0.12)
    s.z += s.noise(4, 3, 2) * 0.25
    grass = np.clip(np.abs(s.Y - 24 - wander) / 24 * 2.4 - 1.35 + s.noise(7, 5, 3) * 0.5, 0, 1)
    s.towards((0.44, 0.50, 0.27), grass)
    return s.finish()


def stone_road(h=32):
    """Slabs that carts have worn smooth, between kerbs, grass creeping in from the sides"""
    s = Strip(h, 68, (0.80, 0.76, 0.68))
    courses(s, 5, 8, 0.45, 0.8, 0.07, seam=(0.58, 0.54, 0.44), bulge=0.4, uneven=0.2)
    s.tint(s.noise(40, 16, 4) * 0.12)
    for y in (10, 22): s.tint(-0.10 * np.exp(-((s.Y - y) / 1.8) ** 2))
    for y in (4.6, 26.4): s.paint(s.rect(0, WIDTH, y - 1.1, y + 1.1), (0.72, 0.69, 0.63), 1.0)
    for x in np.arange(0, WIDTH, 8): s.z[s.rect(x, x + 0.8, 3.4, 5.8) | s.rect(x + 3, x + 3.8, 25.2, 27.6)] = -0.4
    s.towards((0.62, 0.55, 0.40), np.clip(np.abs(s.Y - h / 2) - 12.6, 0, 1))
    return s.finish(relief=0.25, cavity=0.4)


def asphalt(h=32):
    """Dark, lighter where the wheels go, a line on each side, dashes in the middle"""
    s = Strip(h, 69, (0.40, 0.41, 0.43))
    s.tint(s.noise(30, 8, 4) * 0.10)
    for y in (9.5, 13.5, 18.5, 22.5): s.tint(0.10 * np.exp(-((s.Y - y) / 1.0) ** 2))
    for y in (5.6, 25.8): s.paint(s.rect(0, WIDTH, y, y + 0.9), (0.86, 0.86, 0.82))
    for x in np.arange(0, WIDTH, 25.6): s.paint(s.rect(x, x + 11, h / 2 - 0.6, h / 2 + 0.6), (0.90, 0.88, 0.80))
    s.towards((0.62, 0.58, 0.48), np.clip(np.abs(s.Y - h / 2) - 11.6, 0, 1))
    return s.finish()


def rails(h=48):
    s = Strip(h, 64, (0.56, 0.52, 0.47))
    s.z += s.noise(2, 2, 2) * 0.5
    s.tint(s.noise(2, 2, 2) * 0.22)
    for x in np.arange(0, WIDTH, 8): s.paint(s.rect(x + 1.6, x + 5.4, 8, 40), (0.34, 0.25, 0.18), 1.4)
    s.tint(s.noise(20, 3, 3) * 0.08)
    for y in (14, 32):
        s.paint(s.rect(0, WIDTH, y - 0.6, y + 2.0), (0.40, 0.33, 0.29), 2.4)
        s.paint(s.rect(0, WIDTH, y + 0.1, y + 1.5), (0.84, 0.85, 0.88), 3.0, 0.7)
    s.towards((0.44, 0.46, 0.28), np.clip(np.abs(s.Y - 24) / 24 * 5 - 4.2 + s.noise(6, 5, 2) * 0.4, 0, 1))
    return s.finish()


def soil(h=48):
    """Ploughed: furrows run lengthways"""
    s = Strip(h, 65, (0.56, 0.42, 0.29))
    wave = np.sin((s.Y + s.noise(50, 200, 1) * 0.5) * 2 * np.pi / 6)
    s.z += wave * 1.0
    s.tint(wave * 0.14 + s.noise(4, 2, 3) * 0.13 + s.noise(60, 24, 2) * 0.08)
    return s.finish(relief=0.4)


def crops(h=48, seed=66, colour=(0.52, 0.62, 0.28), earth=(0.48, 0.38, 0.26), pitch=6.0, cover=0.62):
    """Rows of young plants on bare earth, lengthways"""
    s = Strip(h, seed, earth)
    phase = np.abs(((s.Y / pitch) % 1) - 0.5) * 2       # 0 on the row
    clump = s.noise(3, 3, 2) * 0.35
    plant = phase < cover + clump
    s.paint(plant, colour, 0)
    s.z += np.where(plant, 2.2 * (1 - phase), 0) + s.noise(2.2, 2.2, 2) * 0.5
    s.tint(np.where(plant, s.noise(2.5, 2, 3) * 0.28, s.noise(6, 4, 2) * 0.08))
    s.tint(s.noise(60, 30, 3) * 0.10)
    return s.finish(relief=0.35, cavity=0.35)


def wheat(h=48):
    s = Strip(h, 67, (0.86, 0.71, 0.36))
    s.tint(s.noise(1.6, 2.2, 3) * 0.24 + s.noise(40, 18, 3) * 0.10)
    s.z += s.noise(1.8, 2.4, 2) * 0.9
    s.rgb[np.abs(s.Y % 16 - 0.7) < 0.8] *= 0.80
    return s.finish(relief=0.4)


def garden(h=48):
    s = Strip(h, 68, (0.44, 0.54, 0.25))
    s.tint(s.noise(6, 6, 4) * 0.24)
    s.z += s.noise(3, 3, 3) * 0.7
    s.towards((0.62, 0.54, 0.36), np.clip(s.noise(26, 18, 3) * 1.6 - 0.6, 0, 0.8))
    return s.finish()


def paddy(h=32):
    """Flooded, rows of seedlings standing in the sky's reflection"""
    s = Strip(h, 69, (0.47, 0.53, 0.52))
    s.tint(s.noise(50, 14, 3) * 0.14)
    s.towards((0.42, 0.37, 0.28), np.clip(s.noise(34, 12, 3) * 0.9 - 0.2, 0, 0.6))
    row = np.abs(((s.Y / 4.0) % 1) - 0.5) * 2
    plant = (row < 0.50 + s.noise(2.4, 2, 2) * 0.35) & (((s.X / 3.2) % 1) < 0.72)
    s.paint(plant, (0.38, 0.50, 0.23), 0.6)
    s.tint(np.where(plant, s.noise(3, 3, 2) * 0.22, 0))
    return s.finish(relief=0.25, cavity=0.3)


def spoil(h=32):
    """Broken rock, trodden and driven over: single stones on dust, no large pattern that would show where it repeats"""
    s = Strip(h, 70, (0.60, 0.55, 0.48))
    s.tint(s.noise(16, 16, 2) * 0.07)
    for size, share, bright in ((1.0, 0.10, 0.12), (1.6, 0.035, 0.18), (2.4, 0.012, 0.22)):
        cells = s.rng.random((int(h / size), int(WIDTH / size)))
        tone = s.rng.uniform(-1, 1, cells.shape).astype(np.float32)
        iy = np.minimum((s.Y / size).astype(int), cells.shape[0] - 1)
        ix = np.minimum((s.X / size).astype(int), cells.shape[1] - 1)
        stone = cells[iy, ix] < share
        s.tint(np.where(stone, tone[iy, ix] * bright + 0.06, 0))
        s.z += np.where(stone, size * 0.5, 0)
    return s.finish(relief=0.35, cavity=0.4)


STRIPS = [
    # (name, painter); neighbours of similar tone, because far away they run into each other
    ("roman_upper", roman_upper), ("roman_ground", roman_ground), ("mud_upper", mud_upper), ("mud_ground", lambda: mud_upper(True)),
    ("timbered_upper", timbered_upper), ("timbered_ground", timbered_ground), ("logs", logs),
    ("asian_upper", asian_upper), ("asian_ground", lambda: asian_upper(True)),
    ("brick_upper", brick_upper), ("brick_ground", lambda: brick_upper(True)),
    ("stucco_upper", stucco_upper), ("stucco_ground", lambda: stucco_upper(True)), ("ribbon", ribbon), ("curtain", curtain),
    ("arcade", arcade), ("gothic", gothic),
    ("plaster", plaster), ("marble", marble), ("flutes", flutes), ("ashlar", ashlar), ("rubble", rubble), ("rock", rock), ("mudbrick", mudbrick), ("brick", brick),
    ("planks", planks), ("wattle", wattle), ("concrete", concrete), ("corrugated", corrugated), ("steel", steel), ("metal", metal),
    ("tiles", tiles), ("glazed", lambda: tiles(48, 47, 4.0, 9, (0.90, 0.90, 0.90), 0.06, 1.3)), ("slates", slates),
    ("shingles", lambda: slates(48, 42, 9, 4.2, (0.84, 0.78, 0.72), 0.15, 1.2)), ("thatch", thatch), ("flat", flat_roof),
    ("sheet", sheet_metal), ("felt", felt), ("cloth", cloth), ("awning", awning), ("foliage", foliage), ("pool", pool),
    ("cobbles", cobbles), ("paving", paving), ("dirt", dirt), ("road", road), ("rails", rails), ("soil", soil), ("crops", crops),
    ("wheat", wheat), ("garden", garden),
    ("paddy", paddy), ("spoil", spoil),      # for improvements only: Buildings.bin does not mention them unless it is made again
    ("stoneroad", stone_road), ("asphalt", asphalt),
]


def build(path):
    """Writes the atlas; returns {name: (top, height)} in pixels and its height"""
    from concurrent.futures import ProcessPoolExecutor
    from PIL import Image
    with ProcessPoolExecutor(4) as pool_:
        images = list(pool_.map(_paint, range(len(STRIPS))))
    top, places = 0, {}
    for (name, _), image in zip(STRIPS, images):
        places[name] = (top, image.shape[0])
        top += image.shape[0]
    height = 1
    while height < top: height *= 2
    atlas = np.full((height, WIDTH, 4), 0.5, np.float32)
    atlas[..., 3] = 0
    for (name, _), image in zip(STRIPS, images): atlas[places[name][0]:places[name][0] + image.shape[0]] = image
    Image.fromarray((atlas * 255 + 0.5).astype(np.uint8), "RGBA").save(path, optimize=True)
    return places, height, top


def _paint(i): return STRIPS[i][1]()


if __name__ == "__main__":
    import sys
    print(build(sys.argv[1]))
