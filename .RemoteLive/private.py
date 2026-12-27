"""Run a private gateway and one independent loopback stream per installed game."""
import json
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
games = json.loads((base/'games.json').read_text())
children = {}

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
        while not stop.exists():
            for name,game in games.items():
                root = base.parents[1]/game['project']
                if (root/'ProjectSettings/ProjectVersion.txt').is_file():
                    ensure(name,root/'Library/BobLive',[sys.executable,'-u','server.py','--auto','--private'])
            ensure('gateway',runtime,[runtime/'RemoteLive.exe'])
            time.sleep(3)
    finally:
        for name,proc in children.items():
            if name=='gateway':
                proc.terminate()
            else:
                (base.parents[1]/games[name]['project']/'Library/BobLive/phone-stop').touch()
        for proc in children.values():
            proc.wait(timeout=20)
