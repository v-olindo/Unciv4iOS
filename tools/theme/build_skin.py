#!/usr/bin/env python3
"""Draws the "Cartographer" skin and writes its config, so the look is original and reproducible.

    pip install pillow numpy
    python3 tools/theme/build_skin.py

Outputs:
  android/Images.Skin/Skins/Cartographer/**.9.png   nine-patches, packed into Skin.atlas when the desktop app starts
  android/assets/jsons/Skins/Cartographer.json      colours, fonts, and which patch each UI element uses

TOKENS below is the single source for colours; docs/ios-port/Design-system.md explains them.
Lengths are stage units ("u"). Patches are drawn at 2 pixels per unit, which SkinConfig.imageScale undoes.
"""
import json
import os
import shutil
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
IMAGES = os.path.join(ROOT, "android", "Images.Skin", "Skins", "Cartographer")
CONFIG = os.path.join(ROOT, "android", "assets", "jsons", "Skins", "Cartographer.json")
SCALE = 2   # output pixels per unit
OVER = 4    # samples per output pixel, each way

TOKENS = {
    # Ink: the desk everything lies on
    "ink-950": "0C1618", "ink-900": "12211F", "ink-850": "14262A", "ink-800": "1A3034", "ink-700": "234145",
    # Verdigris: things you can press, and selection
    "teal-600": "27555A", "teal-500": "32706F", "teal-300": "8ACDC2",
    # Brass: frames, headings, the one main action
    "brass-200": "F1DBA4", "brass-400": "D6AE62", "brass-600": "9C7438", "brass-800": "4A3517",
    # Oxblood: irreversible
    "oxblood-700": "64201F", "oxblood-500": "973432",
    # Paper
    "paper-100": "F2E6C8", "paper-200": "E4D0A3", "paper-400": "BFA26C",
    # Text
    "text": "F7F0DE", "text-muted": "B9C2B8", "text-on-paper": "2B2013", "text-on-brass": "241806",
    # Good and bad differ in lightness and on the blue-orange axis, not red against green
    "good": "7FD0C0", "bad": "F49A6C", "good-on-paper": "17605A", "bad-on-paper": "983414",
}


def rgb(name):
    value = TOKENS.get(name, name)
    return np.array([int(value[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


# ---------------------------------------------------------------- drawing

class Art:
    """A canvas measured in units, y down. Shapes are distance fields: positive inside, in units."""

    def __init__(self, width, height):
        self.width, self.height = width, height
        k = SCALE * OVER
        self.x, self.y = np.meshgrid((np.arange(width * k) + .5) / k, (np.arange(height * k) + .5) / k)
        self.color = np.zeros((height * k, width * k, 3))
        self.alpha = np.zeros((height * k, width * k))

    def box(self, inset=0.0, bottom=True):
        x, y = self.x, self.y
        d = np.minimum(np.minimum(x, self.width - x), y)
        if bottom:
            d = np.minimum(d, self.height - y)
        return d - inset

    def corners(self, bottom=True):
        """Distance to the nearest corner along x and y"""
        dx = np.minimum(self.x, self.width - self.x)
        dy = np.minimum(self.y, self.height - self.y) if bottom else self.y
        return dx, dy

    def scooped(self, radius, bottom=True):
        """A plate with quarter circles cut out of its corners"""
        dx, dy = self.corners(bottom)
        return np.minimum(self.box(bottom=bottom), np.hypot(dx, dy) - radius)

    def rounded(self, radius, bottom=True):
        dx, dy = self.corners(bottom)
        corner = (dx < radius) & (dy < radius)
        return np.where(corner, radius - np.hypot(radius - dx, radius - dy), self.box(bottom=bottom))

    def disc(self, cx, cy, radius):
        return radius - np.hypot(self.x - cx, self.y - cy)

    def fill(self, mask, top, bottom=None, alpha=1.0):
        """Paints where mask is true, optionally as a vertical gradient"""
        top = rgb(top) if isinstance(top, str) else np.array(top, float)
        bottom = top if bottom is None else rgb(bottom) if isinstance(bottom, str) else np.array(bottom, float)
        t = np.clip((self.y / self.height), 0, 1)[..., None]
        paint = top * (1 - t) + bottom * t
        a = (mask * alpha)[..., None]
        old = self.alpha[..., None]
        out = a + old * (1 - a)
        self.color = np.where(out > 0, (paint * a + self.color * old * (1 - a)) / np.maximum(out, 1e-6), 0)
        self.alpha = out[..., 0]

    def shade(self, amount):
        """Adds light (positive) or shadow to what is already there"""
        amount = amount[..., None]
        self.color = np.clip(np.where(amount > 0, self.color + (1 - self.color) * amount, self.color * (1 + amount)), 0, 1)

    def pixels(self):
        h, w = self.height * SCALE, self.width * SCALE
        premultiplied = np.dstack([self.color * self.alpha[..., None], self.alpha])
        small = premultiplied.reshape(h, OVER, w, OVER, 4).mean((1, 3))
        a = small[..., 3:]
        color = np.where(a > 0, small[..., :3] / np.maximum(a, 1e-6), 0)
        # Keep the edge colour under transparent pixels so that filtering makes no dark fringe
        return np.round(np.dstack([color, a]) * 255).astype(np.uint8)


def save(name, art, split, pad=None):
    """split and pad: left, right, top, bottom in units"""
    body = art.pixels()
    h, w = body.shape[:2]
    full = np.zeros((h + 2, w + 2, 4), np.uint8)
    full[1:-1, 1:-1] = body
    black = (0, 0, 0, 255)
    left, right, top, bottom = (round(v * SCALE) for v in split)
    full[0, 1 + left:1 + w - right] = black
    full[1 + top:1 + h - bottom, 0] = black
    if pad is not None:
        left, right, top, bottom = (round(v * SCALE) for v in pad)
        full[-1, 1 + left:1 + w - right] = black
        full[1 + top:1 + h - bottom, -1] = black
    path = os.path.join(IMAGES, name + ".9.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(full).save(path, optimize=True)


def band(d, low, high):
    return (d >= low) & (d < high)


def frame(art, d, brass=1.5, double=True):
    """Aged brass rule: dark outline, bright metal, and a hairline inside like the border of an engraved map"""
    art.fill(band(d, 0, 1), "ink-950", alpha=.85)
    art.fill(band(d, 1, 1 + brass), "brass-200", "brass-600")
    art.fill(band(d, 1 + brass, 1.7 + brass), "ink-950", alpha=.8)
    if double:
        art.fill(band(d, 3.2 + brass, 3.8 + brass), "brass-400", "brass-600", alpha=.55)


def soft(d, reach):
    """1 at the edge, falling to 0 at the given depth"""
    return np.clip(1 - d / reach, 0, 1) ** 2


# ---------------------------------------------------------------- components

def panel(name, radius=6, top="ink-700", bottom="ink-850", alpha=.96, pad=(8, 8, 7, 7), brass=1.5, double=True):
    art = Art(40, 52)
    d = art.scooped(radius)
    art.fill(d >= 0, top, bottom, alpha)
    art.shade(-.35 * soft(d, 11) * (d >= 0))
    frame(art, d, brass, double)
    save(name, art, (14, 14, 14, 14), pad)


def bar(name, edge, top="ink-700", bottom="ink-850"):
    """Full-width strip with its brass rule on one side only"""
    art = Art(16, 40)
    d = art.height - art.y if edge == "bottom" else art.y
    art.fill(d >= 0, top, bottom, .97)
    art.fill(band(d, 0, 1), "ink-950")
    art.fill(band(d, 1, 2.6), "brass-400", "brass-600")
    art.fill(band(d, 2.6, 3.3), "ink-950", alpha=.8)
    art.fill(band(d, 4.8, 5.4), "brass-400", alpha=.45)
    save(name, art, (4, 4, 2, 8) if edge == "bottom" else (4, 4, 8, 2), (0, 0, 0, 3) if edge == "bottom" else (0, 0, 3, 0))


def button(name, top, bottom, rim=("brass-400", "brass-600"), light=.16, rim_alpha=1.0, pressed=False, pad=(15, 15, 9, 9), radius=5, alpha=1.0):
    art = Art(40, 44)
    d = art.scooped(radius)
    art.fill(d >= 0, top, bottom, alpha)
    art.fill(band(d, 0, 1), "ink-950", alpha=.9)
    art.fill(band(d, 1, 2.2), rim[0], rim[1], alpha=rim_alpha)
    art.fill(band(d, 2.2, 2.9), "ink-950", alpha=.55)
    if pressed:
        art.shade(-.30 * soft(np.maximum(art.y - 3, 0), 9) * (d >= 2.9))
    else:
        art.shade(light * band(art.y, 2.9, 4.0) * (d >= 2.9))
        art.shade(-.18 * soft(np.maximum(art.height - art.y - 3, 0), 7) * (d >= 2.9))
    save(name, art, (12, 12, 12, 12), pad)


def outline(name, radius=7, brass=3):
    """Only a brass rule, to be drawn around something selected"""
    art = Art(40, 44)
    d = art.scooped(radius)
    art.fill(band(d, 0, 1), "ink-950", alpha=.85)
    art.fill(band(d, 1, 1 + brass), "brass-200", "brass-400")
    art.fill(band(d, 1 + brass, 1.8 + brass), "ink-950", alpha=.7)
    save(name, art, (12, 12, 12, 12), (0, 0, 0, 0))


def paper(name, radius=5, pad=(12, 12, 6, 6), alpha=1.0, rim=.8):
    """A slip of parchment with an inked border"""
    art = Art(40, 44)
    d = art.scooped(radius)
    art.fill(d >= 0, "paper-100", "paper-200", alpha)
    art.shade(-.22 * soft(d, 8) * (d >= 0))
    art.fill(band(d, 0, 1), "brass-800", alpha=.9)
    art.fill(band(d, 2.6, 3.3), "brass-800", alpha=.45 * rim)
    save(name, art, (12, 12, 12, 12), pad)


def flat(name, color, alpha, pad=None, bottom=None, line=None):
    """Plain fill, for elements that only need colour"""
    art = Art(8, 8)
    art.fill(art.box() >= 0, color, bottom, alpha)
    if line:
        art.fill(art.height - art.y < 1, line, alpha=.6)
    save(name, art, (2, 2, 2, 2), pad)


def tintable(name, shape, width, height, split, pad=None, outline=False):
    """Grey shapes that the game tints: nation colours, states, everything without its own patch"""
    art = Art(width, height)
    d = shape(art)
    if outline:
        art.fill(band(d, 0, 2), (1, 1, 1))
    else:
        art.fill(d >= 0, (1, 1, 1), (.90, .90, .90))
        art.shade(-.38 * band(d, 0, 1.2))
        art.shade(-.10 * soft(d, 5) * (d >= 0))
    save(name, art, split, pad)


def basic_shapes():
    tintable("roundedEdgeRectangle", lambda a: a.rounded(9), 40, 40, (12, 12, 12, 12), (12, 13, 7, 7))
    tintable("roundedEdgeRectangle-mid", lambda a: a.rounded(8), 36, 36, (11, 11, 11, 11), (15, 15, 11, 11))
    tintable("roundedEdgeRectangle-mid-border", lambda a: a.rounded(8), 36, 36, (11, 11, 11, 11), outline=True)
    tintable("roundedEdgeRectangle-small", lambda a: a.rounded(6), 24, 24, (8, 8, 8, 8), (10, 10, 2, 2))
    tintable("roundedTopEdgeRectangle-small", lambda a: a.rounded(6, bottom=False), 24, 14, (8, 8, 8, 0), (10, 10, 8, 0))
    tintable("roundedTopEdgeRectangle-small-border", lambda a: a.rounded(6, bottom=False), 24, 14, (8, 8, 8, 0), outline=True)

    art = Art(12, 12)
    art.fill(art.box() >= 0, (1, 1, 1))
    art.fill(art.box() >= 1, (.12, .12, .12))
    save("rectangleWithOutline", art, (3, 3, 3, 3))

    for pressed in (False, True):
        art = Art(44, 36)
        d = art.scooped(5)
        art.fill(d >= 0, "ink-800", "ink-850")
        art.shade(-.30 * soft(art.y, 9) * (d >= 0))
        art.fill(band(d, 0, 1), "ink-950", alpha=.9)
        art.fill(band(d, 1, 2.2), "brass-400" if pressed else "brass-600", "brass-600")
        # Arrow in the fixed right end
        y = art.y - 18
        if pressed:
            y = -y
        art.fill((np.abs(art.x - 31) < 4 - (y + 2.5)) & (y > -2.5), "brass-200")
        save("select-box-pressed" if pressed else "select-box", art, (12, 21, 12, 12), (12, 22, 8, 8))

        art = Art(26, 26)
        d = art.scooped(3.5)
        art.fill(d >= 0, "ink-800", "ink-850")
        art.fill(band(d, 0, 1), "ink-950", alpha=.9)
        art.fill(band(d, 1, 2.4), "brass-200", "brass-600")
        if pressed:
            art.fill(d >= 3.6, "teal-500", "teal-600")
            short = np.abs((art.x - 9.7) - (art.y - 14.9)) / np.sqrt(2)
            long = np.abs((art.x - 11.6) + (art.y - 16.8)) / np.sqrt(2)
            tick = ((short < 1.5) & (art.x > 6.6) & (art.x < 12.6) & (art.y < 18.8)) | ((long < 1.5) & (art.x > 10.6) & (art.x < 19.6))
            art.fill(tick, "text")
        save("checkbox-pressed" if pressed else "checkbox", art, (0, 0, 0, 0))


def components():
    panel("Panel")
    panel("PanelLarge", radius=10, pad=(10, 10, 10, 10), brass=2.0, alpha=.985)
    panel("PanelQuiet", radius=5, top="ink-800", bottom="ink-850", brass=.9, double=False, pad=(7, 7, 5, 5))
    bar("BarTop", "bottom")
    bar("BarBottom", "top")
    button("Button", "teal-600", "ink-700")
    button("ButtonOver", "teal-500", "teal-600", rim=("brass-200", "brass-400"))
    button("ButtonDown", "ink-800", "teal-600", rim=("brass-200", "brass-400"), pressed=True)
    button("ButtonSelected", "2F7476", "teal-600", rim=("brass-200", "brass-400"))
    button("ButtonQuiet", "ink-800", "ink-850", rim=("brass-600", "brass-600"), rim_alpha=.8, light=.05)
    button("ButtonDisabled", "ink-800", "ink-850", rim=("text-muted", "text-muted"), rim_alpha=.28, light=0)
    button("ButtonPrimary", "E8C67F", "B98B42", rim=("F8E9BE", "brass-600"), light=.35)
    button("ButtonPrimaryOver", "F1D698", "CB9E52", rim=("F8E9BE", "brass-400"), light=.35)
    button("ButtonPrimaryDown", "A67B38", "C99A4E", rim=("brass-200", "brass-600"), pressed=True)
    button("ButtonNegative", "oxblood-500", "oxblood-700")
    button("ButtonNegativeOver", "B24642", "7A2A28", rim=("brass-200", "brass-400"))
    button("ButtonNegativeDown", "511A19", "7A2A28", rim=("brass-200", "brass-400"), pressed=True)
    button("ButtonMain", "ink-700", "ink-850", rim=("brass-200", "brass-400"), pad=(14, 14, 9, 9))
    button("Chip", "ink-700", "ink-850", rim=("brass-600", "brass-600"), pad=(4, 4, 4, 4), alpha=.96)
    button("ChipActive", "paper-100", "paper-200", rim=("brass-400", "brass-600"), pad=(4, 4, 4, 4), light=0)
    button("Field", "ink-850", "ink-800", rim=("brass-600", "brass-600"), rim_alpha=.8, light=0, pad=(12, 12, 8, 8))
    paper("Paper", pad=(16, 14, 7, 7))
    paper("PaperCard", radius=7, pad=(14, 14, 10, 10))
    # Technologies and policies: done is brass, available is verdigris, underway is blue, out of reach is plain ink
    button("CardDone", "745527", "4F3A19", rim=("brass-400", "brass-600"), light=.08)
    button("CardAvailable", "2B716C", "1D4F4D", rim=("teal-300", "3F8C84"), light=.08)
    button("CardCurrent", "386F91", "264F69", rim=("brass-200", "brass-400"), light=.12)
    button("CardQueued", "28536B", "1B3B4E", rim=("7FB2CC", "3E7FA3"), light=.08)
    button("CardLocked", "ink-800", "ink-850", rim=("text-muted", "text-muted"), rim_alpha=.30, light=.03)
    outline("CardSelected")
    # Rolled up end of a parchment
    art = Art(24, 16)
    d = art.rounded(5)
    art.fill(d >= 0, "paper-100", "paper-400")
    art.shade(-.45 * soft(np.maximum(art.height - art.y, 0), 8) * (d >= 0))
    art.fill(band(d, 0, 1), "brass-800", alpha=.9)
    save("Roll", art, (7, 7, 6, 6), (0, 0, 0, 0))
    flat("PaperFlat", "C9AE7C", 1)
    flat("Clear", "ink-950", 0)
    flat("Scrim", "ink-950", .55)
    flat("Sheet", "ink-900", .82)
    flat("Row", "ink-700", .85, bottom="ink-800", line="brass-600")
    flat("RowSelected", "teal-500", .98, bottom="teal-600", line="brass-200")
    flat("Header", "teal-600", .95, bottom="ink-700", line="brass-600")

    # Minimap: brass bezel around the drawn map
    art = Art(24, 24)
    d = art.box()
    art.fill(d >= 0, "ink-950")
    art.fill(band(d, .8, 3.8), "brass-200", "brass-600")
    art.shade(-.35 * band(d, 2.6, 3.8))
    save("Bezel", art, (5, 5, 5, 5), (0, 0, 0, 0))


# ---------------------------------------------------------------- config

def hex_color(name, alpha=1.0):
    r, g, b = rgb(name)
    return {"r": round(r, 4), "g": round(g, 4), "b": round(b, 4), "a": alpha}


def config():
    white = {"r": 1, "g": 1, "b": 1, "a": 1}
    variants = {}

    def use(image, *paths, text=None):
        for path in paths:
            variants[path] = {"image": image, "tint": white}
            if text:
                variants[path]["foregroundColor"] = hex_color(text)

    def tint(color, *paths):
        for path in paths:
            variants[path] = {"tint": hex_color(color)}

    # Scene2D widgets (see ThemeStyles)
    use("Button", "General/Button/Up", "AnimatedMenu/Button")
    use("ButtonOver", "General/Button/Over")
    use("ButtonDown", "General/Button/Down")
    use("ButtonDisabled", "General/Button/Disabled", text="text-muted")
    use("ButtonPrimary", "General/Button/PositiveUp", text="text-on-brass")
    use("ButtonPrimaryOver", "General/Button/PositiveOver")
    use("ButtonPrimaryDown", "General/Button/PositiveDown")
    use("ButtonNegative", "General/Button/NegativeUp")
    use("ButtonNegativeOver", "General/Button/NegativeOver")
    use("ButtonNegativeDown", "General/Button/NegativeDown")
    use("Field", "General/TextField", "General/KeyCapturingButton")
    use("PanelQuiet", "General/List")
    use("PanelQuiet", "OverviewScreen/Empire/Card")
    use("Panel", "NewGameScreen/QuickSetup/Card")
    use("ButtonSelected", "NewGameScreen/QuickSetup/CardSelected")
    # The whole map editor tool drawer draws this, not just its handle
    use("PanelQuiet", "MapEditor/MapEditorToolsDrawer/Handle")

    # World screen
    use("BarTop", "WorldScreen/TopBar/StatsTable", "WorldScreen/TopBar/ResourceTable")
    use("Panel", "WorldScreen/TopBar/LeftAttachment", "WorldScreen/TopBar/RightAttachment", "WorldScreen/UnitTable",
        "WorldScreen/TutorialTaskTable", "WorldScreen/BattleTable", "WorldScreen/AirUnitTable")
    use("PanelQuiet", "WorldScreen/TileInfoTable")
    use("PanelLarge", "WorldScreen/TileInspectionCard", "General/TutorialCard", "General/Popup/InnerTable", "General/AnimatedMenu", "PlayerReadyScreen/Background")
    use("Clear", "WorldScreen/UnitTable/Inner")
    use("ButtonMain", "WorldScreen/NextTurn/Button")
    use("Button", "WorldScreen/PickTechButton")
    use("ButtonSelected", "General/Button/Selected")
    use("ButtonQuiet", "General/Button/Unselected")
    use("Row", "CivilopediaScreen/EntryButton")
    use("RowSelected", "CivilopediaScreen/EntryButtonSelected")
    use("Chip", "WorldScreen/Minimap/LensChip")
    use("ChipActive", "WorldScreen/Minimap/LensChipActive")
    use("Bezel", "WorldScreen/Minimap/Border")
    use("PaperFlat", "WorldScreen/Minimap/Background")
    use("Paper", "WorldScreen/Notification", "OverviewScreen/NotificationOverviewTable/Notification")
    use("PaperCard", "WorldScreen/AlertToast", "General/ToastPopup", "General/Tooltip", text="text-on-paper")

    # Screens made of panels (PanelStyle): city, diplomacy
    use("Panel", "General/Panels/Panel")
    use("PanelLarge", "General/Panels/Card")
    use("Chip", "General/Panels/Chip")
    use("Row", "General/Panels/Row")
    use("RowSelected", "General/Panels/RowSelected")
    use("Header", "General/Panels/Section")
    use("PaperCard", "DiplomacyScreen/Scene", text="text-on-paper")

    # Everything else: base theme only
    use("Scrim", "General/Popup/Background")
    use("Button", "MainMenuScreen/MenuButton")
    use("ButtonDown", "MainMenuScreen/MenuButtonDown")
    use("ButtonPrimary", "MainMenuScreen/MenuButtonPrimary", text="text-on-brass")
    use("ButtonPrimaryDown", "MainMenuScreen/MenuButtonPrimaryDown")
    use("Clear", "MainMenuScreen/Version", text="text-on-paper")
    use("Header", "General/ExpanderTab", "General/ExpanderTab/Header")
    use("Clear", "General/TabbedPager", "MainMenuScreen/Background",
        "TechPickerScreen/Background", "DiplomacyScreen/LeftSide",
        "NewGameScreen/GameOptionsTable", "NewGameScreen/PlayerPickerTable", "NewGameScreen/MapOptionsTable", "NewGameScreen/TopTable",
        "LoadGameScreen/Background", "SaveGameScreen/Background", "MultiplayerScreen/Background")
    use("BarBottom", "TechPickerScreen/BottomTable", "NewGameScreen/BottomTable", "General/PickerPane/BottomTable")

    # New tech tree and policy picker
    use("CardDone", "TechPickerScreen/Card/Researched", "PolicyScreen/Node/Adopted")
    use("CardAvailable", "TechPickerScreen/Card/Available", "PolicyScreen/Node/Adoptable")
    use("CardCurrent", "TechPickerScreen/Card/Researching")
    use("CardQueued", "TechPickerScreen/Card/Queued")
    use("CardLocked", "TechPickerScreen/Card/Locked", "PolicyScreen/Node/Locked")
    use("CardSelected", "TechPickerScreen/Card/Selected", "PolicyScreen/Node/Selected")
    use("Panel", "TechPickerScreen/DetailPanel", "PolicyScreen/DetailPanel")
    use("PanelQuiet", "PolicyScreen/BranchCard")
    use("PaperCard", "WorldScreen/Moment/Card", text="text-on-paper")
    use("PanelQuiet", "WorldScreen/Moment/Footer")
    use("Roll", "WorldScreen/Moment/Roll")
    use("PaperCard", "TechPickerScreen/Banner", text="text-on-paper")

    # States of technologies: done is brass, available is verdigris, the current goal is the bright one
    tint("7F5D2B", "TechPickerScreen/ResearchedTechColor")
    variants["TechPickerScreen/ResearchedTechColor"]["foregroundColor"] = hex_color("text")
    tint("8A4A33", "TechPickerScreen/ResearchedFutureTechColor")
    tint("2C7A74", "TechPickerScreen/ResearchableTechColor")
    tint("3E7FA3", "TechPickerScreen/CurrentTechColor")
    tint("28566F", "TechPickerScreen/QueuedTechColor")
    tint("teal-500", "WorldScreen/NextTurn/ProgressColor")
    for name, color in {"ButtonBGPickable": "teal-600", "ButtonBGPickableSelected": "teal-500", "ButtonBGNotPickable": "ink-900",
                        "ButtonBGNotPickableSelected": "ink-700", "ButtonBGAdopted": "4A3517", "ButtonBGAdoptedSelected": "6B4E22",
                        "BranchBGCompleted": "7F5D2B", "BranchBGNotAdopted": "ink-850", "BranchBGAdopted": "3A2E18",
                        "BranchHeaderBG": "teal-600", "ButtonIconAdopted": "brass-200", "ButtonIconAdoptedSelected": "brass-200",
                        "BranchLabelAdopted": "brass-400"}.items():
        tint(color, "PolicyScreen/Colors/" + name)

    colors = {name: hex_color(name) for name in TOKENS}
    # Names from Skin.json that the game looks up
    colors.update({
        "color": hex_color("brass-600"), "line": hex_color("brass-600"), "selection": hex_color("teal-500"), "highlight": hex_color("brass-400"),
        "pressed": hex_color("teal-600"), "disabled": hex_color("ink-800"), "positive": hex_color("teal-500"),
        "negative": hex_color("oxblood-500"), "negative-highlight": hex_color("B24642"), "negative-selected": hex_color("oxblood-700"),
    })
    colors.update({"promotion-selected": hex_color("3E7FA3"), "promotion-path": hex_color("28566F")})
    return {
        "baseColor": hex_color("teal-600"),
        "clearColor": hex_color("ink-900"),
        "fallbackSkin": "Minimal",
        "imageScale": 1 / SCALE,
        "textFont": "ThemeFonts/UncivChartText.ttf",
        "displayFont": "ThemeFonts/UncivChartDisplay.ttf",
        "backdrop": "Theme/Desk.jpg",
        "mapPaper": "Theme/Parchment.jpg",
        "colors": colors,
        "skinVariants": variants,
    }


# ---------------------------------------------------------------- contrast

def contrast(a, b):
    def luminance(name):
        c = rgb(name)
        c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        return c @ [.2126, .7152, .0722]
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + .05) / (low + .05)


def check_contrast():
    pairs = [("text", "teal-500"), ("text", "ink-700"), ("text", "oxblood-500"), ("text-muted", "ink-800"), ("brass-200", "ink-700"),
             ("brass-400", "ink-700"), ("teal-300", "ink-700"), ("good", "ink-700"), ("bad", "ink-700"), ("text-on-brass", "B98B42"),
             ("text", "745527"), ("text", "2B716C"), ("text", "386F91"), ("text", "28536B"), ("text-muted", "ink-850"),
             ("text-on-paper", "paper-200"), ("good-on-paper", "paper-200"), ("bad-on-paper", "paper-200")]
    for text, background in pairs:
        ratio = contrast(text, background)
        print(f"  {ratio:5.1f}  {text} on {background}")
        assert ratio >= 4.5, f"{text} on {background} fails WCAG AA"


if __name__ == "__main__":
    shutil.rmtree(IMAGES, ignore_errors=True)
    basic_shapes()
    components()
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG, "w") as file:
        json.dump(config(), file, indent=2)
        file.write("\n")
    check_contrast()
