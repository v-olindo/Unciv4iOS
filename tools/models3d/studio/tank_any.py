"""
The Tank of whoever has none of their own: the M4A3 as many armies drove it after the war, without markings and in a greener paint. All of it is in m4.py.
"""
import m4
from m4 import BONES, CREW, RIDE, TOUCH, PICTURE, SKIN, FAR_MAN, SCALE, MAN, clips

MODEL = 'Tank'


def build(w): m4.build(w, star_on=False, color=(0.110, 0.108, 0.058))


def crew(k):
    from crews import commander
    return commander('America')
