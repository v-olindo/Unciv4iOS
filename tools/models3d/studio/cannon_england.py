"""The Cannon of England: a brass 9-pounder on the block trail of 1792 onwards, one beam where others have two, painted the grey of the Ordnance, served by the Royal Artillery of 1812. See cannon.py."""
from cannon import *
import cannon

MODEL = 'Cannon-England'


def build(w): cannon.build(w, color=(0.150, 0.165, 0.170), block=True)


def crew(k): return crew_of('England', k)
