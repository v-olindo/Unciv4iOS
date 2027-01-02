"""The Artillery of England: QF 18-pounder Mk II, with the recuperator on top of the barrel, bound with rope. See fieldgun.py."""
from fieldgun import *
import fieldgun

MODEL, NATION = 'Artillery-England', 'England'


def build(w): fieldgun.build(w, 'England')


def crew(k): return crew_of('England', k)
