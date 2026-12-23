"""
What people of a group do not have in common. Each is built three times; what is the same in all of them is stored once (figure.together).
The game gives every figure of a group another outfit, and with it the stance of the same number (life.py: idle, idle2, idle3).
0: as described in units.py. 1: bareheaded, shield in the nation's other colours. 2: the shield slung over the back in place of a cloak, one hand free.
"""
import armour
import geometry
import guns
import kit
import props

CURRENT = 0

# What can be taken off. Not here: what shows rank or belief, or what the unit is known by.
HATS = ((kit, ('crested_helmet', 'straw_hat', 'sun_hat', 'head_wrap', 'fur_hood')),
        (armour, ('wool_hood', 'felt_hat', 'wool_cap', 'fur_cap', 'pointed_fur_hat', 'cap_helmet', 'conical_helmet', 'spangen_helmet', 'comb_helmet', 'corinthian_helmet', 'fibre_helmet',
                  'great_helm', 'bascinet', 'kettle_hat', 'turban_helmet', 'morion', 'plumed_beret', 'gallic_helmet', 'closed_helmet')), (guns, ('tricorn', 'wide_hat', 'kepi', 'shako', 'peaked_cap', 'pickelhaube', 'pith_helmet', 'papakha', 'fur_busby', 'slouch_hat', 'brodie', 'stahlhelm', 'adrian', 'm1_helmet', 'ssh_helmet', 'type90', 'rimless_helmet', 'cloth_cover')))
HAIR = ((kit, ('short_hair', 'cropped_hair', 'bobbed_hair', 'topknot')), (armour, ('wild_hair', 'roach', 'hair_with_feathers')))
SHIELDS = ((kit, ('round_shield', 'cowhide_shield', 'tall_shield')), (armour, ('scutum', 'oval_shield', 'square_shield', 'feather_shield', 'hoplon', 'tower_shield', 'heater_shield')))


def _is_varied(f): return CURRENT and geometry.LEVEL


def _hat(put_on):
    def draw(f, *a, **k):
        if CURRENT == 1 and _is_varied(f):
            # Decided once it is known whether there is hair already
            dark = sum(f.tone) / 3 < 0.62
            f.later(0, lambda: f.has_hair or kit.short_hair(f, (0.09, 0.07, 0.06) if dark else (0.33, 0.21, 0.12)))
        else: put_on(f, *a, **k)
    return draw


def _hair(grow):
    def draw(f, *a, **k):
        f.has_hair = True
        grow(f, *a, **k)
    return draw


def _shield(take):
    def draw(f, *a, **k):
        if _is_varied(f): f.has_swapped_colors, f.is_slinging = CURRENT == 1, CURRENT == 2 and f.soft and not hasattr(f, 'whole')
        try: take(f, *a, **k)
        finally: f.has_swapped_colors = f.is_slinging = False
    return draw


def _cloak(wear):
    def draw(f, *a, **k):
        if CURRENT != 2 or not _is_varied(f): wear(f, *a, **k)
    return draw


def install():
    for table, wrap in ((HATS, _hat), (HAIR, _hair), (SHIELDS, _shield), (((kit, ('cloak',)),), _cloak)):
        for module, names in table:
            for name in names: setattr(module, name, wrap(getattr(module, name)))
