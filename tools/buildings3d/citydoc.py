#!/usr/bin/env python3
"""Refreshes the tables in docs/ios-port/City-character.md from CityTraits.json and city_sources.json.

Rows keep their order; a new city goes at the end of the last table. Run after editing either file: python3 tools/buildings3d/citydoc.py
"""
import collections
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/ios-port/City-character.md"
HEAD = "| City | Layout | Landmarks | Recalls | Checked | Source |"


def row(city, trait, source):
    link = f"[article]({source['source'].replace('(', '%28').replace(')', '%29')})" if source else ""
    touches = ", ".join(trait.get("touches", []))
    return f"| {city} | {trait.get('layout', '')} | {touches} | {trait.get('note', '')} | {source.get('checked', 'no')} | {link} |"


def main():
    traits = json.loads((ROOT / "android/assets/Models3D/CityTraits.json").read_text())
    sources = json.loads((ROOT / "tools/buildings3d/city_sources.json").read_text())
    lines, seen, last = [], set(), 0
    for line in DOC.read_text().splitlines():
        city = line.split("|")[1].strip() if line.startswith("| ") else ""
        if city == "City": line = HEAD
        elif line.startswith("|---"): line = "|---|---|---|---|---|---|"
        elif city:
            if city not in traits: continue
            seen.add(city)
            line = row(city, traits[city], sources.get(city, {}))
        lines.append(line)
        if city: last = len(lines)
    lines[last:last] = [row(c, traits[c], sources.get(c, {})) for c in traits if c not in seen]
    DOC.write_text("\n".join(lines) + "\n")
    print(collections.Counter(sources.get(c, {}).get("checked", "no") for c in traits))


main()
