"""How each pattern is built. A builder gets a patch.Patch, which it fills with geometry, and the parameters of the material, lengths in metres.

Names and parameters: PATTERNS in ../format.py. BUILDERS: name -> Builder.
"""
import collections

# rows, columns: size in the atlas in texels. span: metres across all rows, for ribbons such as roads; None: by the usual scale. tiles_up: also repeats upwards
Builder = collections.namedtuple("Builder", "make rows columns span tiles_up")
BUILDERS = {}


def pattern(name, rows=48, columns=256, span=None, tiles_up=True):
    def enter(make):
        BUILDERS[name] = Builder(make, rows, columns, span, tiles_up)
        return make
    return enter


from . import masonry, roofs, timber, metal, ground, plain, fronts, europe_modern, asia_americas_fronts, asia_americas_roofs, asia_americas_walls, classical, straw, grain  # noqa: E402,F401
