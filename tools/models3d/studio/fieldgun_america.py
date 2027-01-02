"""The Artillery of America: the French 75 of the American Expeditionary Forces, in olive drab. See fieldgun.py."""
from fieldgun import *
import fieldgun

MODEL, NATION = 'Artillery-America', 'America'


def build(w): fieldgun.build(w, 'America')


def crew(k): return crew_of('America', k)
