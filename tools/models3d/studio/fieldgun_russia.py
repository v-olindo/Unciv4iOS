"""The Artillery of Russia: 76 mm divisional gun model 1902. See fieldgun.py."""
from fieldgun import *
import fieldgun

MODEL, NATION = 'Artillery-Russia', 'Russia'


def build(w): fieldgun.build(w, 'Russia')


def crew(k): return crew_of('Russia', k)
