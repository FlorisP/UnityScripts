"""Controleer de geïnstalleerde hooks zonder push, build of wijzigingen in de game."""
import io, json, os, runpy, subprocess as sp, sys, tempfile
from pathlib import Path
from unittest.mock import patch

home = Path(os.environ['LOCALAPPDATA'])/'UnityAutoAndroid'
projects = json.loads((home/'projects.json').read_text())
for name, config in projects.items():
    root = Path(config['root'])
    os.chdir(root)
    hook = root/'.git/hooks/reference-transaction'
    assert hook.read_bytes() == Path(__file__).with_name('reference-transaction').read_text().encode()
    trigger = runpy.run_path(str(hook))['trigger']
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        queue = folder/'queue'
        queue.mkdir()
        (folder/'projects.json').write_text(json.dumps(projects))
        trigger.__globals__['home'] = folder
        env = dict(os.environ, GIT_OBJECT_DIRECTORY=tmp, GIT_INDEX_FILE=str(folder/'index'))
        def tree(files):
            for path in files:
                blob = sp.check_output(['git','hash-object','-w','--stdin'],input=b'test',env=env).decode().strip()
                sp.check_call(['git','update-index','--add','--cacheinfo','100644',blob,path],env=env)
            return sp.check_output(['git','write-tree'],env=env).decode().strip()
        old = tree([])
        docs = tree(config['docs'])
        mixed = tree(['Assets/Resources/levels.txt'])
        game = tree(['Assets/Example.cs'])
        run = sp.run
        def simulate(args, **kw):
            if args[:2] == ['git','diff']:
                return run(args,env=env)
            assert args[-1]=='Unity-AutoAndroid'
            calls.append(args)
        for before, after, action, expected in [(old,docs,'update by push',0),(old,mixed,'update by push',1),
                (mixed,game,'update by push',1),(old,game,'fetch origin',0),('0'*40,docs,'update by push',1)]:
            calls = []
            url = sp.check_output(['git','remote','get-url','--push','origin'])
            for implicit in (False, True):
                calls.clear()
                entries = len(list(queue.glob('*.job')))
                previous = '0'*40 if implicit else before
                data = io.StringIO(f'{previous} {after} refs/remotes/origin/main\n')
                history = f'{after} {action}'
                if implicit and before != '0'*40:
                    history += f'\n{before} fetch origin'
                with patch.object(sys,'argv',['hook','committed']),patch.object(sys,'stdin',data), \
                        patch.object(sp,'run',simulate),patch.object(sp,'check_output',side_effect=[history.encode(),url]):
                    trigger()
                assert len(calls)==len(list(queue.glob('*.job')))-entries==expected, name
        sha = sp.check_output(['git','rev-parse','origin/main']).strip().decode()
        files = {Path(p) for p in sp.check_output(['git','ls-tree','-r','--name-only',sha]).decode().splitlines()}
        scenes = sp.check_output(['git','show',sha+':ProjectSettings/EditorBuildSettings.asset']).decode()
        enabled = [s.splitlines()[1].split('path: ')[1] for s in scenes.split('- enabled: 1')[1:]]
        assert enabled and all(Path(p) in files for p in enabled), enabled
        assert all((root/p).is_dir() for p in config['local'])
        print(name,sha[:8],len(enabled),'scenes OK')
