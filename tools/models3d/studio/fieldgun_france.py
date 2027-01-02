"""The Artillery of France: canon de 75 modele 1897, in the grey-blue of the French artillery. See fieldgun.py."""
from fieldgun import *
import fieldgun

MODEL, NATION = 'Artillery-France', 'France'


def build(w): fieldgun.build(w, 'France')


def crew(k): return crew_of('France', k)
