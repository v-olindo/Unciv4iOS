"""
The library of stances: what people of the realistic style do while they wait, on the way, when they strike and when they fall, by what they have in their hands.
Distances in metres of a figure 1.78 high, as in kit.py; the right hand is at negative x, forward is +z. Made with posing.py, put onto the skeletons by [install].

A unit whose people do something of their own takes [rig] with three stances, one for each outfit: `Figure(stances.rig('HUMANOID', DIG, CARRY_LOG, LEAN))`.
"""
import rigs
from posing import Hand, Stance, clip, visits

# How things lie in the hand, as they were authored
SWORD, AXE, CLUB, SPEAR, BOW, ARROW = (24, -30, 14), (8, -90, 8), (10, 0, 10), (4, 0, 3), (0, 62, -12), (78, 0, 0)

# --- Free hands

HIP = Hand((0.262, 1.030, 0.085), pole=(1.0, 0.05, -0.55))
BELT = Hand((0.125, 1.060, 0.215), pole=(0.9, -0.5, -0.25))
LOOSE = Hand((0.285, 0.955, 0.120), pole=(0.35, -0.2, -1))
CHEST = Hand((0.060, 1.285, 0.205), pole=(0.8, -0.8, 0.0))
SHADING = Hand((0.085, 1.745, 0.200), pole=(1.0, 0.1, 0.1))  # over the eyes
CHIN = Hand((0.040, 1.475, 0.185), pole=(0.5, -1, 0.1))
STRAP = Hand((0.120, 1.345, 0.165), pole=(0.6, -1, 0.05))  # on the strap of a load


def other(hand):
    """The same for the other side"""
    out = hand.moved()
    for v in (out.at, out.pole, out.up, out.face):
        if v is not None: v[0] = -v[0]
    return out


for _hand in (HIP, BELT, LOOSE, CHEST, SHADING, CHIN, STRAP): _hand.at.setflags(write=True)

# --- Feet: (aside, ahead, turned out, lifted) of the right and of the left one
GUARD_FEET = ((0.135, -0.145, 34, 0), (0.120, 0.165, 8, 0))
ON_RIGHT = ((0.070, -0.020, 16, 0), (0.175, 0.110, 30, 0.018))   # the left leg rests
ON_LEFT = ((0.185, 0.085, 34, 0.018), (0.070, -0.030, 14, 0))
WIDE = ((0.165, -0.035, 24, 0), (0.165, 0.045, 22, 0))

# --- A weapon for one hand, a shield on the other arm

SHIELD_UP = Hand((0.075, 1.205, 0.290), (0, 1, 0.06), (0.10, 0.05, 1), pole=(0.9, -0.6, -0.3))
SHIELD_LOW = Hand((0.315, 0.985, 0.130), (0.10, 1, 0.12), (0.92, 0.04, 0.38), pole=(0.35, -0.1, -1))

# Shield foremost, the weapon half raised, knees soft
ON_GUARD = Stance(Hand((-0.300, 1.120, 0.190), (-0.05, 0.84, 0.54), pole=(-0.8, -0.35, -0.8)), SHIELD_UP, 0.12, GUARD_FEET, hips=(4, -16, 0), trunk=(7, -24, 0), look=(5, -2, 0), low=0.050)
# Weight on the right leg, the weapon over the shoulder, the shield hanging
SLOPED = Stance(Hand((-0.235, 1.215, 0.205), (0.14, 0.78, -0.61), pole=(-0.5, -1, -0.1)), SHIELD_LOW, -1, ON_RIGHT, hips=(0, 6, 0), trunk=(-2, 10, 0), look=(0, 18, 3))
# Weight on the left leg, the weapon let down and forward, a hand on the hip
AT_EASE = Stance(Hand((-0.325, 0.960, 0.150), (-0.10, -0.42, 0.90), pole=(-0.5, -0.1, -1)), HIP, 1, ON_LEFT, hips=(0, -8, 0), trunk=(-2, -14, 0), look=(4, 4, -4))


def _one():
    look = ON_GUARD.but(look=(2, 46, 2), trunk=(5, -10, 0), weight=-0.4)
    lift = ON_GUARD.but(right=Hand((-0.235, 1.330, 0.265), (0.20, 0.97, 0.10), pole=(-0.8, -0.8, -0.3)), trunk=(1, -16, 0), look=(-4, -20, -3), weight=0.5)
    settle = ON_GUARD.but(left_=dict(x=0.03, y=-0.07, z=-0.03), right_=dict(y=-0.06, z=0.02, up=(0, -0.2, 0.2)), low=0.030, look=(6, -34, 0), weight=-0.6)
    around = SLOPED.but(look=(2, -38, -3), trunk=(-1, -4, 0), weight=-0.7)
    bounce = SLOPED.but(right_=dict(y=0.035, x=-0.01, up=(0, 0.15, 0)), trunk=(-3, 12, 2), look=(8, 24, 4))
    swap = SLOPED.but(weight=0.7, feet=((0.150, 0.060, 30, 0.012), (0.085, -0.010, 16, 0)), hips=(0, -4, 0), trunk=(-2, -4, 0), look=(0, 30, 0))
    down = AT_EASE.but(look=(26, -14, 0), trunk=(4, -14, 0), right_=dict(z=0.05, up=(0.15, 0.1, 0)))
    wipe = AT_EASE.but(left=Hand((0.070, 1.735, 0.165), pole=(1.0, -0.2, 0.0)), look=(10, 10, 6), trunk=(0, -6, 0))
    swing = AT_EASE.but(right_=dict(x=-0.06, z=0.10, up=(-0.25, 0.25, 0)), look=(0, -32, 0), weight=0.55)
    return ((ON_GUARD, 12.0, ((0.9, look, 1.5), (4.6, lift, 1.3), (8.4, settle, 1.6))), (SLOPED, 14.0, ((1.0, around, 1.5), (4.6, bounce, 0.3), (8.2, swap, 2.6))), (AT_EASE, 13.0, ((0.9, down, 1.4), (4.6, wipe, 0.8), (8.6, swing, 1.5))))


def _blow():
    wind = ON_GUARD.but(right=Hand((-0.330, 1.560, -0.030), (-0.10, 0.62, -0.78), pole=(-1, 0.1, -0.3)), left_=dict(x=0.02, y=0.06, z=0.03), trunk=(-6, -44, -4), hips=(0, -26, 0), look=(4, -4, 0), weight=-0.8, low=0.065)
    strike = ON_GUARD.but(right=Hand((-0.020, 1.300, 0.440), (0.28, 0.30, 0.91), pole=(-0.9, -0.4, 0)), left=Hand((0.290, 1.160, 0.120), (0, 1, 0.1), (0.7, 0.1, 0.7), pole=(0.6, -0.4, -1)), trunk=(17, 26, 4), hips=(8, 10, 0), look=(10, 0, 0), weight=0.9, low=0.085,
                          feet=((0.135, -0.150, 30, 0.045), (0.125, 0.235, 6, 0)))
    follow = strike.but(right=Hand((0.120, 1.030, 0.380), (0.72, -0.35, 0.60), pole=(-0.8, -0.2, 0.3)), trunk=(21, 34, 6), low=0.095)
    return [(0.0, ON_GUARD), (0.20, wind), (0.25, wind), (0.38, strike), (0.48, follow), (0.58, follow), (0.9, ON_GUARD)]


# --- A spear or staff, its foot on the ground

def _spear(x, y, z, lean=(0, 1, 0), pole=(-0.75, -0.9, -0.2)): return Hand((x, y, z), lean, (0, 0, 1), pole=pole, ground=True)


SPEAR_GUARD = Stance(_spear(-0.345, 1.120, 0.215, (0.02, 1, 0.05)), SHIELD_UP, 0.2, ((0.130, -0.110, 32, 0), (0.115, 0.130, 10, 0)), hips=(2, -12, 0), trunk=(3, -18, 0), look=(2, -2, 0), low=0.032)
SPEAR_SLOPED = Stance(Hand((-0.225, 1.235, 0.205), (0.08, 0.72, -0.69), pole=(-0.5, -1, -0.1)), SHIELD_LOW, -1, ON_RIGHT, hips=(0, 6, 0), trunk=(-1, 10, 0), look=(0, 20, 3))
# Leaning on the shaft
SPEAR_LEANING = Stance(_spear(-0.335, 1.190, 0.255, (0.16, 0.98, -0.10)), HIP, 1, ON_LEFT, hips=(0, -10, 2), trunk=(3, -16, -3), look=(5, 8, -5))


def _with_spear():
    look = SPEAR_GUARD.but(look=(-2, 48, 0), trunk=(1, -4, 0), weight=-0.5)
    stamp = SPEAR_GUARD.but(right=_spear(-0.345, 1.205, 0.215, (0.02, 1, 0.05)), look=(-3, -12, 0), trunk=(0, -16, 0), low=0.018)
    far = SPEAR_GUARD.but(look=(-4, -40, 0), trunk=(2, -26, 0), weight=0.7)
    around = SPEAR_SLOPED.but(look=(2, -36, -3), trunk=(0, -4, 0), weight=-0.7)
    swap = SPEAR_SLOPED.but(weight=0.7, feet=((0.150, 0.060, 30, 0.012), (0.085, -0.010, 16, 0)), hips=(0, -4, 0), trunk=(-1, -4, 0), look=(0, 30, 0))
    down = SPEAR_LEANING.but(look=(24, -10, -4), trunk=(6, -14, -3))
    wipe = SPEAR_LEANING.but(left=Hand((0.070, 1.735, 0.165), pole=(1.0, -0.2, 0.0)), look=(10, 10, 4), trunk=(2, -6, -2))
    over = SPEAR_LEANING.but(weight=-0.6, feet=((0.095, 0.000, 18, 0), (0.165, 0.080, 28, 0.012)), look=(0, -34, 0), trunk=(1, -10, 0))
    return ((SPEAR_GUARD, 12.0, ((0.9, look, 1.5), (4.8, stamp, 0.25), (7.8, far, 2.0))), (SPEAR_SLOPED, 14.0, ((1.0, around, 1.6), (6.4, swap, 3.4))), (SPEAR_LEANING, 13.0, ((0.9, down, 1.4), (4.4, wipe, 0.8), (8.4, over, 2.4))))


def _thrust():
    level = Hand((-0.300, 1.060, -0.160), (0.03, -0.02, 1), (0, -1, 0), pole=(-0.7, 0.2, -1), ground=True)
    back = SPEAR_GUARD.but(right=level, left_=dict(y=0.05, z=0.04), trunk=(3, -40, 0), hips=(0, -28, 0), look=(4, -2, 0), weight=-0.9, low=0.085, feet=GUARD_FEET)
    out = SPEAR_GUARD.but(right=Hand((-0.090, 1.070, 0.640), (0.02, -0.03, 1), (0, -1, 0), pole=(-0.9, -0.5, -0.2), ground=True), left=Hand((0.265, 1.190, 0.160), (0, 1, 0.1), (0.5, 0.1, 0.85), pole=(0.7, -0.4, -0.9)), trunk=(17, 14, 0), hips=(7, 4, 0), look=(7, 0, 0), weight=0.95, low=0.120,
                          feet=((0.135, -0.220, 34, 0.055), (0.120, 0.310, 6, 0)))
    return [(0.0, SPEAR_GUARD), (0.22, back), (0.27, back), (0.39, out), (0.53, out), (0.9, SPEAR_GUARD)]


# --- Bow in the left hand, an arrow in the right

def _bow(x, y, z, up=(0.1, 1, 0.1), face=(0.1, 0, 1), pole=(0.9, -0.5, -0.5)): return Hand((x, y, z), up, face, pole=pole, lean=BOW)
def _arrow(x, y, z, to, pole=(-0.9, -0.5, -0.5)): return Hand((x, y, z), to, pole=pole, lean=ARROW)


# An arrow on the string, the bow across the body
NOCKED = Stance(_arrow(-0.085, 1.115, 0.235, (0.62, -0.32, 0.72)), _bow(0.130, 1.075, 0.365, (-0.50, 0.84, 0.20), (0.62, -0.10, 0.72)), 0.25, GUARD_FEET, hips=(3, -18, 0), trunk=(6, -24, 0), look=(4, -2, 0), low=0.045)
# The bow upright at the side, the other hand with its arrow let down
BOW_DOWN = Stance(_arrow(-0.310, 0.955, 0.135, (0.15, -0.55, 0.82), pole=(-0.5, -0.1, -1)), _bow(0.325, 1.015, 0.165, (0.05, 1, 0.10), (0.35, 0, 0.95), pole=(0.5, -0.1, -1)), -1, ON_RIGHT, hips=(0, 6, 0), trunk=(-1, 8, 0), look=(0, 16, 3))
# Looks along the arrow he holds up
CHECKING = Stance(_arrow(-0.105, 1.360, 0.300, (0.80, 0.18, 0.57)), _bow(0.330, 0.995, 0.130, (-0.10, 0.95, -0.28), (0.45, 0, 0.9), pole=(0.5, -0.1, -1)), 1, ON_LEFT, hips=(0, -8, 0), trunk=(-1, -14, 0), look=(14, 0, -5))


def _with_bow():
    look = NOCKED.but(look=(0, 44, 0), trunk=(3, -8, 0), weight=-0.4)
    half = NOCKED.but(right=_arrow(-0.190, 1.290, 0.200, (0.50, 0.02, 0.86)), left=_bow(0.110, 1.270, 0.410, (-0.20, 0.97, 0.05), (0.50, 0.02, 0.86)), trunk=(3, -34, 0), look=(0, -4, 0), weight=-0.3)
    far = BOW_DOWN.but(look=(-3, -36, 0), trunk=(0, -6, 0), weight=-0.6)
    brow = BOW_DOWN.but(right=_arrow(-0.090, 1.735, 0.185, (-0.75, 0.50, 0.40), pole=(-1, 0, 0)), look=(-2, -14, 0), trunk=(-2, 0, 0))
    idle = CHECKING.but(right=_arrow(-0.300, 0.980, 0.160, (0.20, -0.50, 0.84), pole=(-0.5, -0.1, -1)), look=(2, 26, 0), trunk=(-1, -4, 0))
    nearer = CHECKING.but(right_=dict(x=0.04, y=0.10, z=-0.05, up=(0, 0.1, 0.2)), look=(4, -4, -8))
    return ((NOCKED, 12.0, ((1.0, look, 1.4), (5.6, half, 1.2))), (BOW_DOWN, 14.0, ((1.0, far, 1.5), (5.6, brow, 2.4))), (CHECKING, 13.0, ((1.8, nearer, 1.2), (6.4, idle, 3.2))))


def _shot():
    def aim(hand, trunk=(-2, -64, 0), **more): return Stance(hand, Hand((0.085, 1.455, 0.690), (-0.14, 0.99, 0), (0, 0.02, 1), pole=(0.9, -0.4, -0.3), lean=BOW, ground=True), 0.0, ((0.160, -0.130, 60, 0), (0.130, 0.190, 12, 0)), hips=(0, -44, 0), trunk=trunk, look=(2, -3, 5), low=0.040, **more)
    def drawn(x, y, z, pole=(-1, 0.25, -0.2)): return Hand((x, y, z), (0.06, 0.0, 1), pole=pole, lean=ARROW, ground=True)
    nock, full, loose = aim(drawn(-0.005, 1.430, 0.430, (-1, -0.4, 0))), aim(drawn(-0.060, 1.520, 0.095)), aim(drawn(-0.160, 1.545, -0.050), trunk=(-3, -69, 0))
    return [(0.0, NOCKED), (0.20, nock), (0.45, full), (0.56, full), (0.60, loose), (0.68, loose), (0.9, NOCKED)]


# --- Struck, and falling

def _hit(base):
    back = base.but(trunk_=(-20, 16, 4), hips_=(-7, 10, 0), look_=(-8, 10, 6), low=0.060, weight=-0.8, right=Hand((-0.370, 1.230, 0.200), pole=(-0.7, -0.5, -0.8)), left=Hand((0.330, 1.240, 0.240), pole=(0.8, -0.5, -0.7)),
                    feet=((0.150, -0.230, 26, 0), (0.125, 0.110, 12, 0.030)))
    return [(0.0, base), (0.12, back), (0.20, back), (0.5, base)]


def _die(base):
    """Knees give way, onto the back; one arm beside the head, a hand on the wound, one knee drawn up"""
    struck = base.but(trunk_=(-14, 12, 4), look_=(-10, 8, 8), low=0.050, right=Hand((-0.400, 1.240, 0.170), pole=(-0.7, -0.5, -0.8)), left=Hand((0.100, 1.180, 0.230), pole=(0.9, -0.5, -0.4)))
    keys = clip([(0.0, base), (0.2, struck)], None)
    arms = clip([(0.0, Stance(Hand((-0.430, 1.330, 0.120), pole=(-0.6, -0.8, -0.4)), Hand((0.090, 1.160, 0.215), pole=(0.9, -0.5, -0.4)))), (1.0, Stance(Hand((-0.520, 1.400, -0.040), (-0.55, 0.83, 0.05), pole=(-0.5, -1, -0.15)), Hand((0.075, 1.150, 0.195), pole=(0.9, -0.45, -0.45))))], None)
    def with_arms(pose, k): return {**{b: v for b, v in pose.items() if not b.startswith(('arm', 'fore'))}, **{b: arms[k][1][b] for b in arms[k][1] if b.startswith(('arm', 'fore', 'hand'))}}
    old = rigs.DYING
    for t, pose, height in old:
        if t < 0.3: continue
        pose = with_arms(pose, 0 if t < 0.7 else 1)
        if t > 0.7: pose.update(legR=(-10, 0, -14), shinR=(20, 0, 0), legL=(-44, 0, 12), shinL=(78, 0, 0), head=(8, 34, 0))
        keys.append((t, pose, height))
    from posing import _unwound
    return _unwound(keys)


# --- On the way. The gait itself, hips and legs, is worked out in the game (Gaits.kt); it takes from here how the arms carry things, for each of the three

def _walk(right, left, swing=0.05):
    keys = []
    for (t, pose, height), k in zip(rigs.WALKING, (1, 0, -1, 0, 1)):
        st = Stance(right.moved(z=-swing * k), left.moved(z=swing * k))
        arms = st.solved()[0]
        keys.append((t, {**{b: v for b, v in pose.items() if not b.startswith(('arm', 'fore'))}, **{b: arms[b] for b in arms if b.startswith(('arm', 'fore', 'hand'))}}, height))
    from posing import _unwound
    return _unwound(keys)


CARRIED = {
    'HUMANOID': ((Hand((-0.310, 1.060, 0.215), (-0.04, 0.70, 0.71), pole=(-0.6, -0.4, -1)), Hand((0.200, 1.150, 0.255), (0, 1, 0.1), (0.45, 0.05, 0.9), pole=(0.8, -0.5, -0.6))),
                 (SLOPED.right, Hand((0.300, 1.010, 0.175), (0.08, 1, 0.1), (0.85, 0.05, 0.5), pole=(0.35, -0.1, -1))),
                 (Hand((-0.320, 0.985, 0.170), (-0.10, 0.15, 0.98), pole=(-0.4, -0.2, -1)), Hand((0.275, 1.015, 0.200), pole=(0.3, -0.3, -1)))),
    'SPEARMAN': ((Hand((-0.315, 1.080, 0.225), (0.02, 0.97, 0.24), (0, -0.2, 1), pole=(-0.7, -0.5, -0.9)), Hand((0.200, 1.150, 0.255), (0, 1, 0.1), (0.45, 0.05, 0.9), pole=(0.8, -0.5, -0.6))),
                 (SPEAR_SLOPED.right, Hand((0.300, 1.010, 0.175), (0.08, 1, 0.1), (0.85, 0.05, 0.5), pole=(0.35, -0.1, -1))),
                 (Hand((-0.320, 0.990, 0.140), (0.05, 0.12, 0.99), (0, -1, 0), pole=(-0.4, -0.1, -1)), Hand((0.275, 1.015, 0.200), pole=(0.3, -0.3, -1)))),
    'ARCHER': ((NOCKED.right.moved(y=0.02), NOCKED.left.moved(y=0.01)), (_arrow(-0.285, 1.030, 0.205, (0.15, -0.25, 0.95), pole=(-0.4, -0.2, -1)), _bow(0.290, 1.040, 0.235, (0.05, 0.75, 0.66), (0.3, -0.6, 0.7), pole=(0.4, -0.2, -1))),
               (_arrow(-0.285, 1.030, 0.205, (0.15, -0.25, 0.95), pole=(-0.4, -0.2, -1)), _bow(0.285, 1.030, 0.215, (0.0, 0.45, 0.89), (0.3, -0.85, 0.4), pole=(0.4, -0.2, -1)))),
}


# --- Dug in, and resting

def _kneel(base):
    """One knee on the ground, the shield in front"""
    down = base.but(low=0.440, hips=(2, -10, 0), trunk=(9, -14, 0), look=(4, -2, 0), weight=0, aside=0.0, feet=((0.120, -0.395, 10, 0.030), (0.130, 0.200, 8, 0)))
    look = down.but(look=(0, 40, 0), trunk=(7, -4, 0))
    other_way = down.but(look=(2, -36, 0), trunk=(10, -20, 0))
    return visits(down, 10.0, (1.4, look, 1.3), (5.4, other_way, 1.6))


def _sit():
    """On the ground, knees drawn up, the forearms over them"""
    sit = Stance(Hand((-0.155, 1.175, 0.440), pole=(-0.8, -0.8, 0.1)), Hand((0.150, 1.190, 0.420), (0.1, 0.30, 0.95), (0.25, 0.95, -0.30), pole=(0.9, -0.5, 0.1)), 0, ((0.130, 0.420, 16, 0), (0.150, 0.500, 20, 0)), hips=(-8, 0, 0), trunk=(20, 4, 0), look=(14, 0, 0), low=0.800)
    return visits(sit, 11.0, (1.4, sit.but(look=(30, 6, 4), trunk=(24, 4, 0)), 2.0), (6.0, sit.but(look=(2, 38, 0), trunk=(17, 8, 0)), 1.5))


# --- Riders sit: only trunk and arms are theirs

REINS = Hand((0.085, 1.130, 0.285), pole=(0.9, -0.5, -0.4))


def _seated(stance): return stance.but(hips=(0, 0, 0), weight=0, aside=0.0, ahead=0.0, low=0.0)


def _ridden(kind):
    """Three stances for the saddle and what else happens there, by what is held"""
    shield = Hand((0.150, 1.150, 0.265), (0, 1, 0.1), (0.50, 0.05, 0.86), pole=(0.9, -0.5, -0.5))
    if kind == 'SPEARMAN':
        up = Hand((-0.300, 1.075, 0.230), (0.02, 0.98, 0.20), (0, -0.2, 1), pole=(-0.75, -0.5, -0.8))
        a = Stance(up, shield, trunk=(3, -6, 0), look=(3, -2, 0))
        b = Stance(Hand((-0.230, 1.225, 0.210), (0.06, 0.78, -0.62), pole=(-0.5, -1, -0.1)), shield.moved(y=-0.05), trunk=(0, 10, 2), look=(2, 18, 3))
        c = Stance(up.moved(x=-0.02, y=-0.03, z=0.05, up=(0.05, 0, 0.28)), shield.moved(x=0.05, y=-0.07), trunk=(5, -12, -2), look=(5, -20, -3))
        blow = [(0.0, a), (0.22, a.but(right=Hand((-0.300, 1.160, -0.170), (0.02, -0.16, 1), (0, -1, 0), pole=(-0.7, 0.2, -1), ground=True), trunk=(-2, -34, 0))), (0.38, a.but(right=Hand((-0.200, 1.120, 0.590), (0.02, -0.20, 1), (0, -1, 0), pole=(-0.9, -0.4, -0.2), ground=True), trunk=(18, 16, 0), look=(8, 0, 0))),
                (0.52, a.but(right=Hand((-0.200, 1.115, 0.580), (0.02, -0.21, 1), (0, -1, 0), pole=(-0.9, -0.4, -0.2), ground=True), trunk=(18, 14, 0), look=(8, 0, 0))), (0.9, a)]
    elif kind == 'ARCHER':
        a = NOCKED.but(trunk=(4, -12, 0), look=(4, -2, 0))
        b = BOW_DOWN.but(trunk=(0, 8, 0), right_=dict(y=0.10, z=0.06), left_=dict(y=0.10, z=0.06))
        c = CHECKING.but(trunk=(1, -10, 0), left_=dict(y=0.10, z=0.06))
        blow = [(t, s.but(trunk_=(4, 0, 0))) for t, s in _shot()]
        blow[0], blow[-1] = (0.0, a), (0.9, a)
        for s in (s for _, s in blow):
            for h in (s.right, s.left):
                if h.ground: h.at = h.at + (0, 0, 0)
    else:
        a = Stance(Hand((-0.305, 1.140, 0.215), (-0.05, 0.90, 0.43), pole=(-0.8, -0.4, -0.8)), REINS, trunk=(2, -6, 0), look=(2, -2, 0))
        b = Stance(SLOPED.right, REINS, trunk=(0, 8, 2), look=(0, 18, 3))
        c = Stance(Hand((-0.325, 1.020, 0.170), (-0.25, -0.20, 0.94), pole=(-0.5, -0.1, -1)), REINS.moved(y=-0.02), trunk=(4, -12, -2), look=(4, -18, -3))
        blow = [(t, s) for t, s in _blow()]
        blow = [(t, a if t in (0.0, 0.9) else s.but(left=REINS)) for t, s in blow]
    idles = ((a, 11.0, ((1.4, a.but(look=(0, 44, 0), trunk=(1, 8, 0)), 1.5), (6.2, a.but(look=(16, -10, 0), trunk=(7, -4, 0), right_=dict(y=0.03)), 1.0))),
             (b, 13.0, ((2.4, b.but(look=(0, -40, 0), trunk=(-1, -8, 0)), 1.6), (8.0, b.but(trunk=(-7, 6, 0), look=(-6, 8, 0)), 0.9))),
             (c, 12.0, ((1.6, c.but(look=(2, 34, 0), trunk=(3, 6, 0)), 1.8), (7.4, c.but(look=(24, 0, 0), trunk=(9, -6, 0)), 1.1))))
    back = a.but(trunk=(-20, 14, 6), look=(-14, 10, 6), right=Hand((-0.370, 1.230, 0.200), pole=(-0.7, -0.5, -0.8)), left=Hand((0.300, 1.240, 0.240), pole=(0.8, -0.5, -0.7)))
    limp = a.but(trunk=(26, 10, 12), look=(40, 20, 14), right=Hand((-0.330, 1.000, 0.190), pole=(-0.5, -0.2, -1)), left=Hand((0.240, 1.000, 0.240), pole=(0.5, -0.3, -1)))
    bob = [(0.0, a.but(trunk_=(3, 3, 0))), (0.18, a), (0.36, a.but(trunk_=(-1, -3, 0), right_=dict(y=0.02), left_=dict(y=0.015))), (0.54, a), (0.72, a.but(trunk_=(3, 3, 0)))]
    return idles, blow, [(0.0, a), (0.12, back), (0.5, a)], [(0.0, a), (0.2, back), (0.5, limp), (0.8, limp), (1.2, limp)], bob


# --- Those who do not fight

def _level(x, y, z, pole=None, ground=False): return Hand((x, y, z), (0, 1, 0), (0, 0, 1), pole=pole, ground=ground)  # as it was authored: upright and facing ahead


STAFF = _spear(-0.330, 1.150, 0.270, (0.04, 1, 0.06))
WALKER = Stance(STAFF, STRAP, 0.55, ((0.125, -0.070, 24, 0), (0.095, 0.110, 12, 0)), hips=(3, -8, 0), trunk=(9, -10, 0), look=(3, 2, 0), low=0.030)
CARRIER = Stance(Hand((-0.245, 1.005, 0.165), pole=(-0.6, -0.1, -1)), Hand((0.215, 1.830, 0.060), pole=(1.0, -0.3, 0.3)), -0.9, ((0.060, -0.010, 14, 0), (0.135, 0.080, 24, 0.012)), hips=(0, 8, 0), trunk=(-3, 6, 0), look=(0, 10, 0))
STRAPPED = CARRIER.but(left=STRAP, right=other(STRAP), trunk=(7, 6, 0), look=(2, 10, 0))
YOKE = Stance(Hand((-0.310, 1.485, 0.020), pole=(-0.5, -1, 0.5)), Hand((0.310, 1.485, 0.020), pole=(0.5, -1, 0.5)), 0.6, WIDE, hips=(2, -6, 0), trunk=(6, -8, 0), look=(4, 2, 0), low=0.035)


def family(has_basket):
    """Staff, load on the head or the back, yoke"""
    look = WALKER.but(left=SHADING, look=(-4, 30, 0), trunk=(3, 8, 0), weight=-0.5)
    tired = WALKER.but(trunk=(17, -8, 0), look=(22, 0, 0), low=0.055, left=Hand((0.150, 0.985, 0.300), pole=(0.9, -0.4, -0.2)))
    carry = CARRIER if has_basket else STRAPPED
    around, swap = carry.but(look=(0, -34, 0), trunk_=(0, -12, 0), weight=-0.3), carry.but(weight=0.8, feet=((0.135, 0.070, 26, 0.012), (0.060, -0.020, 14, 0)), look=(4, 24, 0), trunk_=(0, -8, 0), right=other(HIP))
    hitch = YOKE.but(right_=dict(y=0.035), left_=dict(y=0.035), trunk=(1, -6, 3), look=(0, 0, 2), low=0.015)
    glance = YOKE.but(look=(0, -38, 0), trunk=(5, -16, 0), weight=-0.5)
    return ((WALKER, 12.0, ((1.2, look, 1.8), (6.4, tired, 1.9))), (carry, 14.0, ((1.4, around, 1.4), (6.0, swap, 3.4))), (YOKE, 13.0, ((1.4, hitch, 0.3), (4.8, glance, 1.6), (9.6, hitch, 0.3))))


FAMILY_ON_THE_WAY = lambda has_basket: ((_spear(-0.325, 1.120, 0.300, (0.02, 1, 0.10)), STRAP), ((LOOSE_R, CARRIER.left) if has_basket else (other(STRAP), STRAP)), (YOKE.right, YOKE.left))
LOOSE_R = other(LOOSE)

# Workers
TOOL = Stance(Hand((-0.270, 1.090, 0.260), (0.10, 0.60, 0.80), (0, -0.8, 0.6), pole=(-0.8, -0.5, -0.8)), Hand((-0.105, 1.030, 0.215), pole=(0.6, -0.9, 0.2)), 0.2, ((0.160, -0.120, 30, 0), (0.135, 0.190, 10, 0)), hips=(6, -14, 0), trunk=(14, -12, 0), look=(20, -2, 0), low=0.055)


def at_work():
    """Strikes the ground three times and straightens up; brings wood; leans on the spade"""
    raised = TOOL.but(right=Hand((-0.235, 1.600, 0.100), (0.10, 0.75, -0.65), (0, 0.65, 0.75), pole=(-1, 0.1, 0)), left=Hand((-0.060, 1.420, 0.250), pole=(0.7, -0.7, 0.3)), trunk=(-4, -16, 0), look=(14, -2, 0), low=0.030, weight=-0.5)
    struck = TOOL.but(right=Hand((-0.120, 1.060, 0.470), (0.05, -0.20, 1), (0, -1, -0.2), pole=(-0.9, -0.3, 0)), left=Hand((-0.020, 1.010, 0.330), pole=(0.8, -0.7, 0)), trunk=(38, -4, 0), hips=(16, -6, 0), look=(34, 0, 0), low=0.120, weight=0.7)
    upright = TOOL.but(right=Hand((-0.300, 1.000, 0.190), (-0.05, 0.20, 0.98), pole=(-0.5, -0.2, -1)), left=Hand((0.070, 1.735, 0.165), pole=(1.0, -0.2, 0.0)), trunk=(-7, 4, 0), hips=(0, 0, 0), look=(-4, 22, 0), low=0.012, weight=-0.8)
    dig, t = [(0.0, TOOL)], 0.5
    for _ in range(3):
        dig += [(round(t, 2), TOOL), (round(t + 0.55, 2), raised), (round(t + 0.68, 2), raised), (round(t + 0.90, 2), struck), (round(t + 1.15, 2), struck)]
        t += 1.75
    dig += [(round(t, 2), TOOL), (round(t + 0.9, 2), upright), (round(t + 3.1, 2), upright), (12.0, TOOL)]
    log = Stance(Hand((-0.325, 0.950, 0.135), (-0.05, -0.10, 0.99), (0, -1, 0), pole=(-0.5, -0.1, -1)), Hand((0.235, 1.640, 0.215), pole=(1.0, -0.4, 0.2)), 0.8, WIDE, hips=(2, 0, 0), trunk=(5, 4, -4), look=(2, -10, 0), low=0.030)
    shifted = log.but(trunk=(1, 4, 0), left_=dict(y=0.03), low=0.012, look=(-2, -6, 4))
    about = log.but(look=(0, -40, 0), trunk=(4, -8, -4), weight=-0.4)
    spade = Stance(Hand((-0.060, 1.130, 0.370), (0.03, -1, 0.10), (0, 0.1, 1), pole=(-1, -0.4, 0), ground=True), Hand((0.005, 1.330, 0.335), pole=(1, -0.5, 0), ground=True), 1, ON_LEFT, trunk=(13, -4, 0), look=(4, 6, -4), low=0.020)
    return (dig, (log, 14.0, ((1.5, shifted, 0.3), (5.0, about, 2.0), (10.2, shifted, 0.3))), (spade, 13.0, ((1.8, spade.but(look=(0, 40, 0), trunk=(8, 6, 0)), 1.8), (7.0, spade.but(look=(26, 0, 0), trunk=(18, -4, 0)), 1.8))))


WORKERS_ON_THE_WAY = ((SLOPED.right, LOOSE), (Hand((-0.325, 0.965, 0.155), (-0.05, -0.05, 1), (0, -1, 0), pole=(-0.4, -0.2, -1)), Hand((0.235, 1.640, 0.215), pole=(1.0, -0.4, 0.2))), (Hand((-0.225, 1.230, 0.205), (0.10, 0.74, -0.67), pole=(-0.5, -1, -0.1)), LOOSE))


def on_the_lookout():
    """A hand over the eyes; down on one knee to read a track"""
    far = SPEAR_LEANING.but(left=SHADING, look=(-5, 26, 0), trunk=(6, 4, 0), weight=0.8)
    away = far.but(look=(-4, -34, 0), trunk=(6, -18, 0))
    easy = SPEAR_LEANING.but(look=(4, -10, 0))
    crouch = Stance(_spear(-0.380, 0.900, 0.260, (0.05, 1, 0.02)), Hand((0.185, 0.980, 0.420), pole=(0.9, -0.4, 0)), 0, ((0.125, -0.300, 14, 0.030), (0.130, 0.190, 10, 0)), hips=(8, -6, 0), trunk=(26, -8, 0), look=(30, 6, 0), low=0.420, aside=0.0)
    ground = crouch.but(left=Hand((0.100, 0.420, 0.560), pole=(0.9, 0.2, -0.3), ground=True), trunk=(44, -2, 0), look=(44, 0, 0))
    ahead = crouch.but(look=(-4, 22, 0), trunk=(16, 0, 0))
    return ((far, 12.0, ((1.8, away, 1.8), (7.0, easy, 2.2))), (crouch, 14.0, ((1.0, ground, 2.2), (6.0, ahead, 2.6))), (SPEAR_SLOPED, 13.0, ((1.4, SPEAR_SLOPED.but(look=(0, -36, 0), trunk=(0, -6, 0)), 1.8), (7.0, SPEAR_SLOPED.but(left=SHADING, look=(-4, 24, 0)), 2.2))))


# Great people
DIGNIFIED = dict(feet=((0.095, -0.030, 20, 0), (0.120, 0.090, 22, 0.006)), hips=(0, 4, 0))


def _one_person(base, seconds, *others): return ((base, seconds, others),) * 3


def astronomer():
    hold = Stance(_level(-0.235, 1.235, 0.330, (-0.8, -0.8, -0.4)), _level(0.170, 1.075, 0.330, (0.9, -0.6, -0.4)), -0.8, trunk=(-2, 6, 0), look=(6, 14, 0), **DIGNIFIED)
    sky = hold.but(right=_level(-0.200, 1.520, 0.350, (-0.9, -0.7, 0.2)), look=(-26, 8, 0), trunk=(-8, 0, 0))
    read = hold.but(left=_level(0.110, 1.200, 0.330, (0.9, -0.6, -0.4)), look=(30, 14, 0), trunk=(6, 10, 0), right_=dict(y=-0.06))
    return _one_person(hold, 13.0, (1.4, sky, 2.2), (7.2, read, 2.6)), ((hold.right, hold.left),)


def merchant():
    weigh = Stance(_level(-0.235, 1.190, 0.430, (-0.8, -0.8, -0.3), True), _level(0.265, 1.060, 0.230, (0.6, -0.4, -1)), 0.8, trunk=(3, -6, 0), look=(16, -18, 0), feet=((0.125, 0.070, 26, 0.010), (0.085, -0.030, 18, 0)))
    higher = weigh.but(right=_level(-0.200, 1.330, 0.440, (-0.9, -0.7, 0), True), look=(10, -16, 4))
    offer = weigh.but(left=_level(0.160, 1.230, 0.420, (0.8, -0.8, -0.2)), look=(2, 18, 0), trunk=(6, 8, 0), weight=-0.5)
    return _one_person(weigh, 13.0, (1.4, higher, 1.8), (6.8, offer, 2.4)), ((_level(-0.270, 1.090, 0.300, (-0.7, -0.6, -0.8)), _level(0.275, 1.000, 0.190, (0.4, -0.3, -1))),)


def builder():
    stand = Stance(_level(-0.350, 1.110, 0.290, (-0.7, -0.8, -0.3), True), _level(0.215, 1.120, 0.225, (0.8, -0.5, -0.8)), -0.8, trunk=(2, 8, 0), look=(2, 8, 0), feet=((0.080, -0.030, 16, 0), (0.160, 0.110, 30, 0.014)))
    sight = stand.but(trunk=(12, -16, -4), look=(6, -12, -10), low=0.060, weight=-0.3)
    plans = stand.but(left=_level(0.130, 1.215, 0.300, (0.9, -0.6, -0.4)), look=(28, 16, 0), trunk=(6, 10, 0))
    return _one_person(stand, 13.0, (1.4, sight, 2.4), (7.2, plans, 2.4)), ((_level(-0.330, 1.100, 0.300, (-0.7, -0.6, -0.8)), stand.left),)


def painter():
    def brush(x, y, z, to): return Hand((x, y, z), to, pole=(-0.9, -0.6, 0.1), lean=(40, 0, 16))
    jar = Hand((0.265, 0.935, 0.215), pole=(0.7, -0.2, -1))
    a = Stance(brush(-0.020, 1.185, 0.385, (0.80, -0.20, -0.55)), jar, -0.9, trunk=(6, 8, 0), look=(30, 26, 0), **DIGNIFIED)
    strokes = [(0.0, a)]
    for i, (x, y) in enumerate(((0.03, 0.05), (0.00, -0.05), (0.04, -0.01), (-0.01, 0.06), (0.02, -0.03), (0.0, 0.0))): strokes.append((round(0.9 + 0.8 * i, 2), a.but(right=brush(-0.020 + x, 1.185 + y, 0.385, (0.80, -0.20 - y, -0.55)), look=(30 - 40 * y, 26, 2 * (i % 2)))))
    think = a.but(right=brush(-0.160, 1.430, 0.260, (-0.15, 0.95, 0.25)), look=(4, -20, -7), trunk=(-3, 0, 0), weight=0.7, feet=((0.140, 0.080, 28, 0.012), (0.080, -0.030, 18, 0)))
    strokes += [(5.8, a), (6.7, think), (9.6, think), (10.6, a), (12.0, a)]
    return (strokes,) * 3, ((brush(-0.270, 1.060, 0.270, (0.1, 0.5, 0.86)), jar),)


def preacher():
    stand = Stance(_level(-0.345, 1.130, 0.290, (-0.7, -0.8, -0.3), True), _level(0.250, 1.120, 0.300, (0.8, -0.6, -0.6), True), -0.7, trunk=(1, 4, 0), look=(4, 8, 0), **DIGNIFIED)
    def swung(z, y): return stand.but(left=Hand((0.240, 1.140 + y, 0.330 + 0.06 * z), (0, 0.9, -0.42 * z), (0, 0.42 * z, 0.9), pole=(0.8, -0.6, -0.6), ground=True))
    bow = stand.but(trunk=(14, 2, 0), look=(30, 4, 0), low=0.030)
    keys = [(0.0, stand), (1.0, stand)] + [(round(1.5 + 0.55 * i, 2), swung((1, -1)[i % 2], 0.03)) for i in range(6)] + [(5.0, stand), (6.6, stand), (7.6, bow), (9.4, bow), (10.6, stand), (12.0, stand)]
    return (keys,) * 3, ((stand.right, _level(0.260, 1.060, 0.250, (0.6, -0.4, -1))),)


def prophet():
    stand = Stance(_level(-0.345, 1.150, 0.290, (-0.7, -0.8, -0.3), True), CHEST, -0.7, trunk=(1, 4, 0), look=(4, 8, 0), **DIGNIFIED)
    bless = stand.but(left=Hand((0.250, 1.560, 0.390), pole=(0.7, -1, 0.1)), look=(-3, 14, 0), trunk=(-4, 8, 0))
    sky = stand.but(left=Hand((0.420, 1.610, 0.230), pole=(0.5, -1, 0.2)), look=(-28, 4, 0), trunk=(-9, 0, 0), weight=0.3)
    return _one_person(stand, 13.0, (1.2, bless, 2.4), (7.0, sky, 2.4)), ((stand.right, LOOSE),)


def inquisitor():
    stand = Stance(_level(-0.300, 1.240, 0.300, (-0.8, -0.8, -0.3)), _level(0.130, 1.160, 0.270, (0.9, -0.6, -0.4)), 0.7, trunk=(2, -6, 0), look=(8, -6, 0), **DIGNIFIED)
    light = stand.but(right=_level(-0.230, 1.540, 0.360, (-0.9, -0.7, 0.2)), look=(4, 24, 0), trunk=(6, 10, 0), low=0.030)
    read = stand.but(left=_level(0.090, 1.260, 0.290, (0.9, -0.6, -0.4)), look=(28, 10, 0), trunk=(5, 2, 0))
    return _one_person(stand, 13.0, (1.2, light, 2.4), (7.0, read, 2.4)), ((stand.right, stand.left),)


_KEPT = {}


def of(name, kind='HUMANOID', *about):
    """The skeleton of one of those above, made once"""
    key = (name, kind, *about)
    if key not in _KEPT:
        made = globals()[name](*about)
        if name == 'family': made = made, FAMILY_ON_THE_WAY(*about)
        elif name == 'at_work': made = made, WORKERS_ON_THE_WAY
        elif name == 'on_the_lookout': made = made, None
        _KEPT[key] = rig(kind, *made[0], carried=made[1])
    return _KEPT[key]


# --- Onto the skeletons

ON_FOOT = {'HUMANOID': (_one, _blow), 'SPEARMAN': (_with_spear, _thrust), 'ARCHER': (_with_bow, _shot)}
IDLES = ('idle', 'idle2', 'idle3')


def _idles(loops, sway=1.0):
    """[loops]: (stance, seconds, others as in posing.visits) or a list of (seconds, stance)"""
    return {name: clip(loop if isinstance(loop, list) else visits(loop[0], loop[1], *loop[2]), 0.25 if isinstance(loop, list) else 0.5, 1.0, sway) for name, loop in zip(IDLES, loops)}


def _clips(kind):
    loops, blow = ON_FOOT[kind]
    loops = loops()
    first = loops[0][0]
    out = _idles(loops)
    out['attack'] = clip(blow(), 0.06)
    out['hit'] = clip(_hit(first), 0.1)
    out['die'] = _die(first)
    for name, hands in zip(('walk', 'walk2', 'walk3'), CARRIED[kind]): out[name] = _walk(*hands)
    out['guard'] = clip(_kneel(loops[0][0]), 0.5, 0.8, 0.5)
    out['rest'] = clip(_sit(), 0.5, 1.2, 0.5)
    return out


def rig(kind, *loops, carried=None, attack=None):
    """A skeleton of its own for a unit: [loops] are (stance, seconds, others as in posing.visits) for each of its three people, [carried] the hands on the way"""
    old = getattr(rigs, kind)
    clips = dict(old.clips)
    if loops:
        loops = [l if isinstance(l, (tuple, list)) else (l, 12.0, ()) for l in loops]
        first = loops[0][0][1] if isinstance(loops[0], list) else loops[0][0]
        loops += [loops[-1]] * (3 - len(loops))
        clips.update(_idles(loops))
        clips['hit'], clips['die'] = clip(_hit(first), 0.1), _die(first)
        if attack: clips['attack'] = clip(attack, 0.06)
    if carried:
        carried = list(carried) + [carried[-1]] * (3 - len(carried))
        clips.update({name: _walk(*hands) for name, hands in zip(('walk', 'walk2', 'walk3'), carried)})
    return rigs.Rig(old.bones, clips, old.shape, old.hand_scale)


def _mount(rig_, kind):
    upper = [b for b in rigs.UPPER if b in rig_.bones]
    idles, blow, hit, die, bob = _ridden(kind)
    made = {name: clip([(t, _seated(s)) for t, s in visits(base, seconds, *others)], 0.5, 1.0, 1.0) for name, (base, seconds, others) in zip(IDLES, idles)}
    for name, keys, step in (('attack', blow, 0.06), ('hit', hit, 0.1), ('die', die, 0.2), ('walk', bob, None)): made[name] = clip([(t, _seated(s)) for t, s in keys], step)
    for name, keys in made.items():
        old = rig_.clips.get(name)
        if old is None: continue
        end = old[-1][0]
        k = end / keys[-1][0]
        theirs = [(round(t * k, 3), {b: pose[b] for b in upper}, 0) for t, pose, _ in keys]
        theirs[-1] = (end, *theirs[-1][1:])
        rig_.clips[name] = rigs.together([(t, {b: v for b, v in pose.items() if b not in upper}, h) for t, pose, h in old], theirs)


MOUNTED = {'RIDER': 'HUMANOID', 'LANCER': 'SPEARMAN', 'MOUNTED_ARCHER': 'ARCHER', 'CAMEL_ARCHER': 'ARCHER', 'CHARIOT': 'ARCHER', 'ELEPHANT': 'ARCHER'}


def install():
    """Onto the finished skeletons of rigs.py, after life.py"""
    for kind in ON_FOOT: getattr(rigs, kind).clips.update(_clips(kind))
    for name, kind in MOUNTED.items(): _mount(getattr(rigs, name), kind)
