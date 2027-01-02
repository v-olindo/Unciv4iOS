"""The Cannon of France: the same gun of Gribeauval, served by the foot artillery of Napoleon, dark blue with scarlet plumes and epaulettes. Everything else is in cannon.py."""
from cannon import *
import cannon

MODEL = 'Cannon-France'


def build(w): cannon.build(w)


def crew(k): return crew_of('France', k)
