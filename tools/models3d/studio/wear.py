"""
What use leaves on clothes and kit. Every material of a person gets it at the end, by where it is on him and how the surface is bent there: mud that climbs from the shoes, splashes above it, grime in hollows,
rubbed edges, sweat at neck and armpits, worn knees and elbows, cloth bleached on shoulders and hats, patches of old stains. Nothing stays one colour over more than a hand's breadth.
"""
import bpy
import human

NEVER = ('hair', 'skin', 'eye', 'iris', 'brow', 'beard', 'fire', 'strand', 'lash', 'tear')
METAL = ('steel', 'plate', 'iron', 'mail', 'brass', 'bronze', 'gilt', 'blade', 'hilt', 'lock', 'barrel', 'mounts', 'bayonet', 'lamellae', 'tin', 'silver', 'rod', 'button', 'stud', 'ring')


def keeps(m):
    """Whether a material has its own colour where the rest of its piece takes the nation's: metal, leather, wood, and cloth that was given a colour. What is to be dyed is made white or grey."""
    name = m.name.lower()
    if 'own' in m: return bool(m['own'])
    if name.endswith('cloth') and 'tone' in m: pass  # "studded cloth" is no metal
    elif any(n in name for n in METAL) or any(n in name for n in ('leather', 'belt', 'strap', 'wood', 'bone', 'ivory', 'white', 'gold', 'braid', 'fur')): return True
    if 'tone' not in m: return False
    tone = list(m['tone'])
    return max(tone) - min(tone) > 0.035 or max(tone) < 0.40


def lived(body, rig, parts, seed=0, mud=0.55, grime=0.55):
    """[mud]: how much at the shoes, [grime]: how much everywhere"""
    def at(b): return tuple(human.at(rig, b))
    spots = [(at(f'lowerleg01.{s}'), 0.085, 'dust') for s in 'RL'] + [(at(f'lowerarm01.{s}'), 0.060, 'dust') for s in 'RL'] + [(at('neck01'), 0.085, 'sweat')]
    spots += [((p[0] * 0.92, p[1], p[2] - 0.075), 0.065, 'sweat') for p in (at('upperarm01.R'), at('upperarm01.L'))]
    done = set()
    for kind, things in parts.items():
        if kind in ('hair', 'body', 'eyes', 'skin'): continue
        for thing in things:
            try: materials = thing.data.materials
            except ReferenceError: continue
            for m in materials:
                if not m or m.name in done or any(n in m.name.lower() for n in NEVER): continue
                done.add(m.name)
                _worn(m, spots, seed, mud, grime)
    return len(done)


def _worn(m, spots, seed, mud, grime):
    t = m.node_tree
    shader = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not shader: return
    metal = any(n in m.name.lower() for n in METAL)
    # Materials of materials.py have rubbed edges, dark hollows and mud of their own
    has = any(n.type == 'NEW_GEOMETRY' for n in t.nodes)
    edges, mud = (0.35, mud * 0.5) if has else (1.0, mud)
    socket = shader.inputs['Base Color']
    def node(kind, **sets):
        n = t.nodes.new(kind)
        for k, v in sets.items(): setattr(n, k, v)
        return n
    def do(kind, a, b=None, c=None, clamp=False):
        n = node('ShaderNodeMath', operation=kind, use_clamp=clamp)
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: t.links.new(x, n.inputs[i])
        return n.outputs[0]
    def ramp(x, a, b):
        """0 at [a], 1 at [b], smoothly"""
        n = node('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        t.links.new(x, n.inputs['Value'])
        up = b > a
        n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = (a, b) if up else (b, a)
        n.inputs['To Min'].default_value, n.inputs['To Max'].default_value = (0.0, 1.0) if up else (1.0, 0.0)
        return n.outputs[0]
    def mixed(a, b, k, blend='MIX'):
        n = node('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        t.links.new(k, n.inputs[0]) if not isinstance(k, (int, float)) else setattr(n.inputs[0], 'default_value', k)
        for i, x in ((6, a), (7, b)):
            if isinstance(x, tuple): n.inputs[i].default_value = (*x, 1)
            else: t.links.new(x, n.inputs[i])
        return n.outputs[2]
    geometry = node('ShaderNodeNewGeometry')
    place = node('ShaderNodeVectorMath', operation='ADD')
    t.links.new(geometry.outputs['Position'], place.inputs[0])
    place.inputs[1].default_value = (seed * 3.7 + 1.3, seed * 1.9, 0)
    def noise(scale, detail=4, rough=0.6):
        n = node('ShaderNodeTexNoise')
        t.links.new(place.outputs[0], n.inputs['Vector'])
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = scale, detail, rough
        return n.outputs[0]
    split = node('ShaderNodeSeparateXYZ')
    t.links.new(geometry.outputs['Position'], split.inputs[0])
    z = split.outputs[2]
    up = node('ShaderNodeSeparateXYZ')
    t.links.new(geometry.outputs['Normal'], up.inputs[0])
    if socket.links: color = socket.links[0].from_socket
    else:
        rgb = node('ShaderNodeRGB')
        rgb.outputs[0].default_value = socket.default_value
        color = rgb.outputs[0]
    big, mid, fine = noise(5.5, 5), noise(19, 6, 0.65), noise(95, 4, 0.7)
    # Old stains and fading, in patches a hand wide and in flecks
    color = mixed(color, (0.66, 0.62, 0.57) if not metal else (0.60, 0.57, 0.54), do('MULTIPLY', ramp(big, 0.42, 0.66), (1.15 if metal else 0.95) * grime), 'MULTIPLY')
    color = mixed(color, (0.70, 0.66, 0.60), do('MULTIPLY', ramp(mid, 0.50, 0.68), 1.10 * grime), 'MULTIPLY')
    if not metal:  # sun on what looks up
        color = mixed(color, (1.16, 1.13, 1.06), do('MULTIPLY', do('MULTIPLY', ramp(up.outputs[2], 0.35, 0.95), ramp(z, 1.0, 1.35)), 0.65), 'MULTIPLY')
    # Hollows hold dirt, edges are rubbed
    bend = geometry.outputs['Pointiness']
    hollow, rubbed = ramp(bend, 0.492, 0.440), ramp(bend, 0.515, 0.580)
    color = mixed(color, (0.36, 0.30, 0.24), do('MULTIPLY', hollow, do('ADD', 0.60 * grime * edges, do('MULTIPLY', mid, 1.1 * grime * edges))), 'MULTIPLY')
    color = mixed(color, (1.42, 1.40, 1.36) if metal else (1.26, 1.22, 1.15), do('MULTIPLY', rubbed, do('MULTIPLY', ramp(fine, 0.30, 0.62), edges)), 'MULTIPLY')
    # Knees, elbows, neck, armpits
    for spot, wide, what in spots:
        d = node('ShaderNodeVectorMath', operation='DISTANCE')
        t.links.new(geometry.outputs['Position'], d.inputs[0])
        d.inputs[1].default_value = spot
        k = do('MULTIPLY', ramp(d.outputs['Value'], wide * 1.5, wide * 0.4), ramp(mid, 0.25, 0.65))
        if what == 'dust' and not metal: color = mixed(color, (0.30, 0.235, 0.165), do('MULTIPLY', k, 0.75 * grime))
        elif what == 'sweat' and not metal: color = mixed(color, (0.58, 0.54, 0.47), do('MULTIPLY', k, 1.1 * grime), 'MULTIPLY')
    # Mud: thick on the shoes, thinning to the knee, and splashes beyond
    edge = do('ADD', z, do('MULTIPLY', do('SUBTRACT', mid, 0.5), 0.42))
    layer = do('MULTIPLY', ramp(edge, 0.46, 0.05), do('ADD', 0.35, do('MULTIPLY', fine, 0.9)), clamp=True)
    splash = do('MULTIPLY', ramp(noise(62, 2, 0.5), 0.655, 0.70), ramp(z, 0.80, 0.30))
    earth = mixed((0.145, 0.102, 0.064), (0.27, 0.205, 0.135), ramp(fine, 0.35, 0.65))
    dirt = do('MULTIPLY', do('MAXIMUM', layer, do('MULTIPLY', splash, 0.9)), mud * 1.5, clamp=True)
    color = mixed(color, earth, dirt)
    # Rust and tarnish in flecks on what is steel or brass, most of it in hollows and near rivets
    if metal and not has:
        bitten = do('MULTIPLY', do('ADD', ramp(noise(33, 7, 0.72), 0.575, 0.70), do('MULTIPLY', hollow, 0.6)), 1.3 * grime, clamp=True)
        steel = not any(n in m.name.lower() for n in ('brass', 'bronze', 'gilt', 'gold'))
        color = mixed(color, (0.150, 0.085, 0.048) if steel else (0.17, 0.125, 0.065), do('MULTIPLY', bitten, 0.60))
    t.links.new(color, socket)
    # Gloss is as uneven as colour: greased and rubbed places shine, dust, mud and rust do not
    rough = shader.inputs['Roughness']
    value = rough.links[0].from_socket if rough.links else float(rough.default_value)
    base = float(rough.default_value) if not rough.links else (0.34 if metal else 0.72)
    def towards(value, there, k):
        n = node('ShaderNodeMix')
        t.links.new(k, n.inputs[0])
        t.links.new(value, n.inputs[2]) if not isinstance(value, float) else setattr(n.inputs[2], 'default_value', value)
        n.inputs[3].default_value = there
        return n.outputs[0]
    leather = not metal and base < 0.72
    value = towards(value, min(0.97, base + (0.24 if metal or leather else 0.06)), do('MULTIPLY', ramp(big, 0.40, 0.62), 0.9))
    value = towards(value, min(0.97, base + 0.16), do('MULTIPLY', ramp(mid, 0.48, 0.66), 0.8))
    value = towards(value, max(0.16 if metal else 0.38, base - (0.10 if metal else 0.20)), do('MULTIPLY', rubbed, edges))
    value = towards(value, 0.72 if metal else 0.97, do('MULTIPLY', hollow, 0.9))
    if metal and not has: value = towards(value, 0.84, bitten)
    value = towards(value, 0.97, dirt)
    t.links.new(value, rough)
