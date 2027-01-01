"""
Fetches the base human: MakeHuman's body, shapes, skeleton and skins (CC0), as packed for npm by the ara3d project. 100 MB, checked against its published sum, into studio/data.
Only data is taken from it, nothing of it is run. python3 tools/models3d/studio/fetch.py
"""
import base64
import hashlib
import io
import os
import tarfile
import urllib.request

URL = 'https://registry.npmjs.org/ara3d-data/-/ara3d-data-1.4.0.tgz'
SUM = 'qgfC8Y6zxFBqHnEQpLPBw77ork592V7IMYHe+UEmNWWqC7qPsPvtYW8VvFeMNxkH7yOGXRmckuMUQL0u1udtGQ=='
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
WANTED = ('LICENSE.txt', 'base.pack', 'targets.pack', 'web/textures/skin_')

raw = urllib.request.urlopen(URL, timeout=300).read()
assert base64.b64encode(hashlib.sha512(raw).digest()).decode() == SUM, 'Not the file this was made with'
with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
    for member in tar:
        name = member.name.removeprefix('package/assets/')
        if not member.isfile() or not name.startswith(WANTED) or '..' in name: continue
        path = os.path.join(DATA, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as out: out.write(tar.extractfile(member).read())
print('The base human is in', DATA)
