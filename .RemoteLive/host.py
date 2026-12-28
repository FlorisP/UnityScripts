"""Launch only the saved project, in a separate Unity cache."""
import asyncio
import json
import os
import re
import shutil
import stat
import subprocess
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent
GAMES = json.loads((BASE/'games.json').read_text())
ID = os.environ.get('REMOTELIVE_GAME','party')
GAME = GAMES[ID]
ROOT = BASE.parents[1]/GAME['project']
COPY = ROOT/'Library'/GAME['copy']
CACHE = ROOT/'Library/BobLive'
IGNORE = {'.git', '.android', '.agents', '.BobLive', '.RemoteLive', 'HubForceResolve.cs', 'HubForceResolve.cs.meta'}


def remove(entry):
    if entry.is_dir():
        shutil.rmtree(entry.path)
    else:
        os.unlink(entry.path)


def changed(a, b):
    return a.st_size != b.st_size or a.st_mtime_ns != b.st_mtime_ns


def sync(src, dest):
    dest.mkdir(exist_ok=True)
    remaining = {e.name: e for e in os.scandir(dest)}
    for entry in remaining.values():
        if entry.stat(follow_symlinks=False).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise RuntimeError(f'Redirected cache entry: {entry.path}')
    copied = 0
    files = {e.name: e for e in os.scandir(src) if e.name not in IGNORE} if src else {}
    # Add the batch-only script to the mirror and keep its Unity-generated GUIDs.
    if dest == COPY/'Assets':
        files.setdefault('Editor', None)
        if 'RemoteLiveAudio.cs' in files:
            raise RuntimeError('RemoteLiveAudio.cs already exists in project Assets')
        files['RemoteLiveAudio.cs'] = BASE/'RemoteLiveAudio.cs'
        remaining.pop('RemoteLiveAudio.cs.meta', None)
        if 'Editor.meta' not in files:
            remaining.pop('Editor.meta', None)
    if dest == COPY/'Assets/Editor':
        files['BobLivePlayHost.cs'] = Path(__file__).with_name('PlayHost.cs')
        if GAME.get('adapter') == 'touch':
            files['TouchStream.cs'] = BASE/'TouchStream.cs'
            remaining.pop('TouchStream.cs.meta', None)
        adapter = ROOT/GAME['scene']
        for script in (adapter.parent/'.RemoteLive').glob('*.cs'):
            files[script.name] = script
            remaining.pop(script.name+'.meta', None)
        remaining.pop('BobLivePlayHost.cs.meta', None)
    for name, entry in files.items():
        old = remaining.pop(name, None)
        target = dest/name
        directory = entry is None or entry.is_dir()
        if old and directory != old.is_dir():
            remove(old)
            old = None
        if directory:
            copied += sync(entry, target)
        elif not old or changed(entry.stat(), old.stat()):
            shutil.copy2(entry, target)
            copied += 1
    for entry in remaining.values():
        remove(entry)
    return copied


def prepare():
    if not (ROOT/GAME['scene']).is_file():
        raise RuntimeError('Missing start scene')
    if COPY.resolve() != COPY:
        raise RuntimeError('Playtest copy is redirected')
    COPY.mkdir(exist_ok=True)
    marker = COPY/'.bob-live'
    if any(COPY.iterdir()) and not marker.exists():
        raise RuntimeError('Unknown playtest folder')
    marker.touch()
    lock = COPY/'Temp/UnityLockfile'
    if lock.exists():
        if lock.resolve() != lock:
            raise RuntimeError('Unexpected Unity lock path')
        # A terminated batch process can leave its lock file behind.
        check = """$ErrorActionPreference='Stop'
        $editors = Get-CimInstance Win32_Process -Filter "Name='Unity.exe'"
        if ($editors | Where-Object { !$_.CommandLine -or $_.CommandLine -like '*SESSION_NAME*' }) { exit 1 }
        """
        check = check.replace("SESSION_NAME", COPY.name)
        result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', check],
                                creationflags=subprocess.CREATE_NO_WINDOW, timeout=45)
        if result.returncode:
            raise RuntimeError('Playtest copy is busy or its status is unknown')
        lock.replace(CACHE/'previous-UnityLockfile')
    version = (ROOT/'ProjectSettings/ProjectVersion.txt').read_text().splitlines()[0].split()[1]
    if not re.fullmatch(r'\d+\.\d+\.\d+f\d+', version):
        raise ValueError('Unknown Unity version')
    unity = Path('C:/Program Files/Unity/Hub/Editor')/version/'Editor/Unity.exe'
    if not unity.is_file():
        raise FileNotFoundError(unity)
    start = time.monotonic()
    copied = 0
    for name in ('Assets', 'Packages', 'ProjectSettings'):
        dest = COPY/name
        if dest.exists():
            if dest.is_symlink() or dest.is_junction() or dest.resolve().parent != COPY:
                raise RuntimeError('Unexpected cache path')
        copied += sync(ROOT/name, dest)
    print(f'RemoteLive copied {copied} files in {time.monotonic()-start:.2f}s', flush=True)
    return unity


async def run():
    unity = await asyncio.to_thread(prepare)
    proc = await asyncio.create_subprocess_exec(
        str(unity), '-batchmode', '-remoteLiveScene', GAME['scene'], '-projectPath', str(COPY), '-executeMethod', 'BobLivePlayHost.Run',
        *(['-remoteLandscape'] if GAME.get('landscape') else []),
        '-logFile', str(CACHE/'play.log'), creationflags=subprocess.CREATE_NO_WINDOW)
    return await proc.wait()


if __name__ == '__main__':
    print(prepare())
