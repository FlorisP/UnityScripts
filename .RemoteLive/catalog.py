"""Discover opted-in neighbours. Only the supervisor allocates ports and cache names."""
import json
import os
from pathlib import Path
import re

BASE = Path(__file__).resolve().parent
PORTS = range(18769, 20000)


def read_games():
    if file := os.environ.get('REMOTELIVE_CATALOG'):
        return json.loads(Path(file).read_text(encoding='utf-8'))
    games = {}
    discover(games)
    return games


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
    projects = {g['project'] for g in games.values()}
    used = {g['port'] for g in games.values()}
    pending = []
    for root in sorted(parent.resolve().iterdir()):
        if root.name in projects or root.name.startswith(('.', '~')):
            continue
        marker = root/'RemoteLive.json'
        if not marker.is_file() or not (root/'ProjectSettings/ProjectVersion.txt').is_file() or root.resolve()!=root:
            continue
        try:
            cfg = json.loads(marker.read_text(encoding='utf-8-sig'))
            if not isinstance(cfg,dict) or cfg.keys()-{'landscape','route','port','copy','adapter'}:
                raise ValueError('Unknown RemoteLive settings')
            key = cfg.get('route',re.sub('[^a-z0-9]','',root.name.lower()))
            if not isinstance(key,str) or not re.fullmatch('[a-z0-9][a-z0-9-]{0,62}',key):
                raise ValueError('Invalid route')
            if key in ('gateway','route','live','status'):
                raise ValueError('Reserved route')
            copy = cfg.get('copy',key+'LivePlayer')
            if not isinstance(copy,str) or not re.fullmatch('[A-Za-z0-9_-]+LivePlayer',copy):
                raise ValueError('Invalid test copy name')
            if 'port' in cfg and (type(cfg['port']) is not int or cfg['port'] not in PORTS):
                raise ValueError('Invalid local port')
            adapter = cfg.get('adapter','touch')
            if adapter not in ('touch','project') or type(cfg.get('landscape',False)) is not bool:
                raise ValueError('Invalid adapter or orientation')
            start_scene(root)
            game = dict(project=root.name,copy=copy)
            if adapter=='touch':
                game['adapter'] = adapter
            if cfg.get('landscape'):
                game['landscape'] = True
            pending.append((key,cfg.get('port'),game))
        except (OSError,ValueError) as exc:
            print(root.name,exc,flush=True)

    # Honour fixed ports before allocating defaults, regardless of folder order.
    for key,port,game in sorted(pending,key=lambda item:item[1] is None):
        if port is None:
            port = next((p for p in PORTS if p not in used),None)
        if key in games or port is None or port in used:
            print(game['project'],'Route or port unavailable',flush=True)
            continue
        used.add(port)
        games[key] = dict(game,port=port)
