"""Every unit model. The key is the file name: Unit, Unit-Culture or Unit-Nation."""
import kit
from g3dj import NATION1, NATION2, Figure
from rigs import HUMANOID

# Where figures stand on the tile, in world units
SQUAD = [(0.0, 0, 0.24), (-0.36, 0, -0.12), (0.36, 0, -0.10)]


def warrior():
    """Late Stone Age fighter: hide kilt, pelt, stone-headed club, painted hide shield"""
    f = Figure(HUMANOID)
    kit.body(f, (0.76, 0.56, 0.42), shoes=kit.LEATHER)
    kit.kilt(f, kit.HIDE, 0.38, 0.215)
    kit.sash_panel(f, kit.WHITE, NATION1)
    kit.belt(f, kit.LEATHER)
    kit.shoulder_fur(f, kit.FUR)
    kit.short_hair(f, (0.24, 0.15, 0.09))
    kit.beard(f, (0.24, 0.15, 0.09))
    kit.headband(f, kit.WHITE, NATION2)
    kit.club(f)
    kit.round_shield(f)
    return f, SQUAD


def warrior_egypt():
    """Old to Middle Kingdom foot soldier: linen kilt, bobbed hair, copper axe with a crescent blade, tall cowhide shield"""
    f = Figure(HUMANOID)
    kit.body(f, (0.60, 0.40, 0.26))
    kit.kilt(f, kit.LINEN, 0.42, 0.20)
    kit.sash_panel(f, kit.WHITE, NATION1, 0.30)
    kit.belt(f, kit.WHITE, NATION1)
    kit.bobbed_hair(f, kit.BLACK)
    kit.headband(f, kit.WHITE, NATION2)
    kit.crescent_axe(f)
    kit.cowhide_shield(f)
    return f, SQUAD


def warrior_east_asia():
    """Shang-era foot soldier: hide armour over a robe, bronze helmet with a plume, dagger-axe (ge), framed hide shield"""
    f = Figure(HUMANOID)
    kit.body(f, (0.86, 0.68, 0.52), kit.WHITE, NATION1, shoes=kit.BLACK)
    kit.kilt(f, kit.WHITE, 0.50, 0.22, NATION1)
    kit.scale_vest(f, kit.LEATHER, kit.BRONZE)
    kit.belt(f, kit.BLACK)
    kit.short_hair(f, kit.BLACK)
    kit.crested_helmet(f, kit.BRONZE, kit.WHITE, NATION2)
    kit.dagger_axe(f)
    kit.tall_shield(f)
    return f, SQUAD


UNITS = {
    'Warrior': warrior,
    'Warrior-Egypt': warrior_egypt,
    'Warrior-EastAsia': warrior_east_asia,
}
