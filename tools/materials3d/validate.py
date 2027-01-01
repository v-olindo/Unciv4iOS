#!/usr/bin/env python3
"""Checks the materials and the tables of who uses them:  python3 tools/materials3d/validate.py [group]   Exit code 1 if something is wrong."""
import glob
import os
import sys

import format as f

group = sys.argv[1] if len(sys.argv) > 1 else None
bad = warned = 0
seen = {}
for path in f.files():
    errors, warnings = f.check(path)
    name = os.path.splitext(os.path.basename(path))[0]
    if name in seen: errors.append("the same id as " + seen[name])
    seen[name] = os.path.relpath(path, f.HERE)
    if group and os.path.basename(os.path.dirname(path)) != group: continue
    bad += len(errors)
    warned += len(warnings)
    for e in errors: print("ERROR %s: %s" % (seen[name], e))
    for w in warnings: print("warning %s: %s" % (seen[name], w))
for path in sorted(glob.glob(os.path.join(f.ASSIGN, (group or "*") + ".json"))):
    for e in f.check_assignment(path, seen):
        bad += 1
        print("ERROR %s: %s" % (os.path.relpath(path, f.HERE), e))
print("%d materials, %d errors, %d warnings" % (len(seen), bad, warned))
sys.exit(1 if bad else 0)
