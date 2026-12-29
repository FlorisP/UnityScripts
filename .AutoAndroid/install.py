import json, os, re, shutil, subprocess as sp, sys
from pathlib import Path

src = Path(__file__).resolve().parent
home = Path(os.environ['LOCALAPPDATA'])/'UnityAutoAndroid'
home.mkdir(exist_ok=True)
(home/'queue').mkdir(exist_ok=True)
registry = home/'projects.json'
projects = json.loads(registry.read_text()) if registry.exists() else {}
android = Path('C:/Program Files/Unity/Hub/Editor/6000.7.1f1/Editor/Data/PlaybackEngines/AndroidPlayer')
key = sp.check_output([android/'OpenJDK/bin/keytool.exe', '-list', '-keystore',
                       Path.home()/'.android/debug.keystore', '-storepass', 'android',
                       '-alias', 'androiddebugkey'])
cert = re.search(rb'(?:[A-F0-9]{2}:){31}[A-F0-9]{2}', key)[0].decode().replace(':','').lower()
hooks = []
for arg in sys.argv[1:]:
    root = Path(arg).resolve(strict=True)
    hook = root/'.git/hooks/reference-transaction'
    if hook.exists() and '# Unity-AutoAndroid local trigger' not in hook.read_text():
        raise ValueError(hook)
    if sp.run(['git','config','--get','core.hooksPath'], cwd=root).returncode != 1:
        raise ValueError('core.hooksPath')
    remote = sp.check_output(['git','remote','get-url','--push','origin'], cwd=root).decode().strip()
    repo = re.fullmatch(r'(?:https://github.com/|git@github.com:)FlorisP/([\w-]+)\.git', remote)[1]
    candidates = [p for p in (root/'Assets').glob('*/*.txt') if p.parent.name.startswith(('+','@'))]
    if not candidates and repo == 'Brainmaxxing-9000':
        candidates.append(root/'Assets/+Brainmaxxing9000/Brainmaxxing9000.txt')
    notes, = candidates
    note = notes.relative_to(root).as_posix()
    docs = ['AGENTS.md', 'README.md', note, note+'.meta']
    docs.extend(p.relative_to(root).as_posix() for p in (root/'Tools').glob('*/README.md'))
    local = []
    scripts = notes.parent/'Scripts/+UnityScripts'
    if scripts.is_symlink() or scripts.is_junction():
        if scripts.resolve(strict=True) != src.parent:
            raise ValueError(scripts)
        local.append(scripts.relative_to(root).as_posix())
    elif repo not in ('MyLittleRoomies2','Wordfitt'):
        raise ValueError('Ontbrekende koppeling ' + str(scripts))
    if repo == 'Sandbox':
        local.extend(['Assets/Plugins/Sirenix', 'Assets/Plugins/Easy Save 3'])
    prefix = 'com.floris.test.' if repo in ('MyLittleRoomies','MyLittleRoomies2','Wordfitt','Spinblades') else 'com.floris.'
    package = prefix + repo.lower().replace('-', '')
    projects[repo] = dict(repo=repo, root=str(root), id=package, cert=cert, docs=docs, local=local)
    hooks.append(hook)
    print(repo, package, note)
if not hooks or len({c['id'] for c in projects.values()}) != len(projects):
    raise ValueError('Controleer projecten en package-ID’s')
for name in ['worker.py','AutoAndroid.cs']:
    shutil.copyfile(src/name, home/name)
registry.write_text(json.dumps(projects, indent=2))
for hook in hooks:
    hook.write_bytes((src/'reference-transaction').read_text().encode())
