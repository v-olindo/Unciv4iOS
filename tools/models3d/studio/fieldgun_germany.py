"""The Artillery of Germany: 7.7 cm Feldkanone 96 neuer Art, in the patches of colour of 1917. See fieldgun.py."""
from fieldgun import *
import fieldgun

MODEL, NATION = 'Artillery-Germany', 'Germany'


def build(w): fieldgun.build(w, 'Germany')


def crew(k): return crew_of('Germany', k)
