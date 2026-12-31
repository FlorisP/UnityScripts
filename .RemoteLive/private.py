"""Run a private gateway and one independent loopback stream per installed game."""
import json
from catalog import discover
from pool import Pool, available_ram
import os
from pathlib import Path
import subprocess as sp
import sys
import time

base = Path(__file__).resolve().parent
runtime = Path(os.environ['LOCALAPPDATA'])/'RemoteLive'
stop = runtime/'stop'
os.chdir(base)
for name in ('TS_AUTHKEY','TS_CLIENT_ID','TS_CLIENT_SECRET'):
    os.environ.pop(name,None)
os.environ['TS_NO_LOGS_NO_SUPPORT'] = 'true'
games = {}
children = {}
catalog = runtime/'catalog.json'
os.environ['REMOTELIVE_CATALOG'] = str(catalog)

def ensure(name, cache, command):
    proc = children.get(name)
    if proc and proc.poll() is None:
        return
    cache.mkdir(parents=True,exist_ok=True)
    with (cache/'private.log').open('ab',buffering=0) as log:
        children[name] = sp.Popen(command, env=dict(os.environ, REMOTELIVE_GAME=name),
            stdin=sp.DEVNULL,stdout=log,stderr=log,creationflags=sp.CREATE_NO_WINDOW)

if __name__ == '__main__':
    stop.unlink(missing_ok=True)
    try:
        pool = Pool(runtime, {})
        published = -1
        while not stop.exists():
            discover(games)
            if len(games)!=published:
                tmp = catalog.with_suffix('.tmp')
                tmp.write_text(json.dumps(games),encoding='utf-8')
                try:
                    tmp.replace(catalog)
                except PermissionError:
                    time.sleep(.1)
                    continue
                published = len(games)
            for name,game in games.items():
                root = base.parents[1]/game['project']
                if (root/'ProjectSettings/ProjectVersion.txt').is_file():
                    pool.caches[name] = root/'Library/BobLive'
                    ensure(name,pool.caches[name],[sys.executable,'-u','server.py','--auto','--private'])
            ensure('gateway',runtime,[runtime/'RemoteLive.exe'])
            try:
                available = available_ram()
                stopped = pool.relieve_pressure(available)
                if stopped is not None:
                    print(f'Low memory ({available // 1024**2} MiB available), closing {stopped}', flush=True)
            except OSError as exc:
                print('Memory check skipped:', exc, flush=True)
            time.sleep(3)
    finally:
        for name,proc in children.items():
            if name=='gateway':
                proc.terminate()
            else:
                (base.parents[1]/games[name]['project']/'Library/BobLive/phone-stop').touch()
        for proc in children.values():
            proc.wait(timeout=20)
