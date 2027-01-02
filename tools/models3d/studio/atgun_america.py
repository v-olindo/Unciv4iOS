"""Anti-Tank Gun of America: see atgun.py"""
import atgun
from atgun import *
from atgun_crew import crew_of

MODEL, NATION = 'Anti-Tank Gun-America', 'America'


def build(w): atgun.build(w, NATION)


def crew(k): return crew_of(NATION, k)
