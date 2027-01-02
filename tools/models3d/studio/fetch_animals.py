"""
Fetches the sculpts that the animals of the studio start from, each under the licence its author gave it, into studio/data/animals. Taken from Objaverse (Allen Institute for AI, ODC-By 1.0), which
mirrors models of Sketchfab with their licences; every one is checked against its sum. Only shapes and pictures are read, nothing is run. python3 tools/models3d/studio/fetch_animals.py
"""
import hashlib
import os
import sys
import urllib.request

BASE = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/'
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'animals')
# name: (path, sha256, title, author, licence, page)
WANTED = {
    'horse': ('glbs/000-115/f753ec2a20c24063ac0b9bccd04329b2.glb', '4cfbd106d76368c5da7875fa4833aa4607642e4239f6a5e746f08b09e7300f03', '1801005 - Ping Pong', 'artylobster', 'CC BY 4.0', 'https://sketchfab.com/3d-models/f753ec2a20c24063ac0b9bccd04329b2'),
    'camel': ('glbs/000-104/b34b67a69a094177b2d8ea0de5459670.glb', '624386f9f8505ce44118fcc88185339bb61f78cb72eea2495639fda16e2aa789', 'Arabian Camel (Medium)', 'KhalifaHawill', 'CC BY 4.0', 'https://sketchfab.com/3d-models/b34b67a69a094177b2d8ea0de5459670'),
    'elephant': ('glbs/000-112/6cad81c7b8354744b9c387e9b788c30d.glb', '251a4cfcf4cf4ce2a2652a9816514dad2f4cd28e07ab7ba438cc6403dd15c916', 'Elephant', 'Felix.Barthel', 'CC BY 4.0', 'https://sketchfab.com/3d-models/6cad81c7b8354744b9c387e9b788c30d'),
    'horse_skeleton': ('glbs/000-005/eaca504567604e879b8ab2cf2763025e.glb', '9a28a22d9e194454f1557409cdc1aa99e2f3af4696ce6ad151fcbec73c8ebdc0', 'Horse Skeleton', 'diegoluga', 'CC BY 4.0', 'https://sketchfab.com/3d-models/eaca504567604e879b8ab2cf2763025e'),
}


def fetch(name):
    path, total, *_ = WANTED[name]
    out = os.path.join(DATA, name + '.glb')
    if os.path.exists(out) and hashlib.sha256(open(out, 'rb').read()).hexdigest() == total: return out
    raw = urllib.request.urlopen(urllib.request.Request(BASE + path, headers={'User-Agent': 'asset-fetch/1.0'}), timeout=300).read()
    assert hashlib.sha256(raw).hexdigest() == total, name + ': not the file this was made with'
    os.makedirs(DATA, exist_ok=True)
    with open(out, 'wb') as file: file.write(raw)
    return out


if __name__ == '__main__':
    for name in sys.argv[1:] or WANTED: print(fetch(name), '-', ', '.join(WANTED[name][2:5]))
