#!/usr/bin/env python3
"""Renders the sitters. The game's images are made from these by present.py. See README.md

    MAKEHUMAN=<clone of makehumancommunity/makehuman> python build.py [--draft] [--out DIR] [--shots bust,medal] [names...]
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))



def sitters():
    """name to (function, view)"""
    from leaders import SITTERS
    import leaders_ancient, leaders_medieval, leaders_modern  # noqa: F401  they enter themselves
    return SITTERS


def main():
    a = argparse.ArgumentParser()
    a.add_argument("names", nargs="*")
    a.add_argument("--out", default="portraits-out")
    a.add_argument("--size", type=int, default=900)
    a.add_argument("--samples", type=int, default=32)
    a.add_argument("--draft", action="store_true")
    a.add_argument("--shots", default="bust")
    a.add_argument("--turn", type=float)
    o = a.parse_args()
    import studio as st
    everyone = sitters()
    os.makedirs(o.out, exist_ok=True)
    size, samples = (600, 14) if o.draft else (o.size, o.samples)
    for name in o.names or everyone:
        started = time.time()
        make, view = everyone[name]
        st.reset()
        make()
        import anim
        anim.meet_the_eye(view)
        built = time.time() - started
        file = os.path.abspath(os.path.join(o.out, name))
        turn = view["turn"] if o.turn is None else o.turn
        for shot in o.shots.split(","):
            if shot == "medal":
                st.medal(view["centre"], view["height"] * 1.02)
                st.render(file + ".medal.png", size, samples)
            else:
                st.lights(turn)
                st.camera(turn, 3, view["centre"], view["height"])
                st.render(file + ".png", size, samples)
        print(f"DONE {name}: built in {built:.0f} s, all {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
