"""Machine Gun of Germany: the same gun, and the men of 1916 in field grey with the steel helmet; see machine_gun.py"""
import machine_gun
from machine_gun import *
from machine_gun_crew import crew_of

MODEL, NATION = 'Machine Gun-Germany', 'Germany'


def build(w): machine_gun.build(w, (0.066, 0.070, 0.038))


def crew(k): return crew_of(NATION, k)
