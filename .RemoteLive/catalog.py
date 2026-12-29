"""Discover opted-in neighbours. Only the supervisor allocates ports and cache names."""
import json
import os
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent
CATALOG = Path(os.environ.get('REMOTELIVE_CATALOG', BASE/'games.json'))


def read_games():
    return json.loads(CATALOG.read_text(encoding='utf-8'))


def start_scene(root):
    settings = (root/'ProjectSettings/EditorBuildSettings.asset').read_text(encoding='utf-8')
    match = re.search(r'^ *- enabled: 1[ \t]*\r?\n +path: (.+)$', settings, re.M)
    if not match:
        raise ValueError('No enabled build scene')
    scene = match[1].strip()
    if scene.startswith('"'):
        scene = json.loads(scene)
    elif scene.startswith("'"):
        scene = scene[1:-1].replace("''", "'")
    path = root/scene
    if (not scene.startswith('Assets/') or not scene.endswith('.unity')
            or not path.resolve().is_relative_to(root.resolve()/'Assets') or not path.is_file()):
        raise ValueError('Missing or invalid start scene')
    return scene


def discover(games, parent=BASE.parents[1]):
    # Keep assigned IDs and ports stable until the supervisor exits.
    projects = {g['project']: key for key,g in games.items()}
    for root in sorted(parent.resolve().iterdir()):
        if root.name.startswith(('.', '~')) or not (root/'RemoteLive.json').is_file():
            continue
        if not (root/'ProjectSettings/ProjectVersion.txt').is_file() or root.resolve()!=root:
            continue
        key = projects.get(root.name)
        if key:
            continue
        try:
            cfg = json.loads((root/'RemoteLive.json').read_text(encoding='utf-8-sig'))
            if not isinstance(cfg,dict) or cfg.keys()-{'landscape','route'}:
                raise ValueError('Expected optional route and landscape')
            key = cfg.get('route',re.sub('[^a-z0-9]','',root.name.lower()))
            if not isinstance(key,str) or not re.fullmatch('[a-z0-9][a-z0-9-]{0,62}',key):
                raise ValueError('Invalid route')
            if key in games or key in ('gateway','route','live','status'):
                raise ValueError('Duplicate or reserved route')
            start_scene(root)
            port = max(g['port'] for g in games.values())+1
            games[key] = dict(project=root.name,copy=key+'LivePlayer',port=port,
                              adapter='touch',landscape=cfg.get('landscape') is True)
        except (OSError,ValueError) as exc:
            print(root.name,exc,flush=True)
