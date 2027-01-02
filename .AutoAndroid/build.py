"""Queue one explicitly requested Android build from the game root."""
import argparse, json, os, subprocess as sp, time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--expect', help='Alleen deze vooraf gecontroleerde commit bouwen')
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--local', action='store_true', help='Alleen lokaal bouwen voor RemoteLive')
    target.add_argument('--release', action='store_true', help='Privé op GitHub publiceren (standaard)')
    args = parser.parse_args()
    root = Path.cwd()
    home = Path(os.environ['LOCALAPPDATA'])/'UnityAutoAndroid'
    sha = sp.check_output(['git', 'rev-parse', '--verify', 'HEAD^{commit}'], text=True).strip()
    mode = 'local' if args.local else 'release'
    if args.expect and sha != args.expect:
        parser.error('De gekozen commit is gewijzigd.')
    if not args.local and sha != sp.check_output(['git','rev-parse','origin/main'], text=True).strip():
        parser.error('Controleer eerst of HEAD op origin/main staat.')
    if root == Path(__file__).resolve().parents[2]/'Party Bobs':
        home = root/'Build/ApkAutomation'
        task = 'PartyBobs-Android'
        source = root/'Assets/+PartyBobs/.android/worker.py'
        payload = f'{mode} {sha}'
    else:
        projects = json.loads((home/'projects.json').read_text())
        matches = [name for name,c in projects.items() if Path(c['root']) == root]
        if len(matches) != 1:
            parser.error('Registreer het spel eerst met .AutoAndroid/Install.ps1.')
        repo = matches[0]
        task = 'Unity-AutoAndroid'
        source = Path(__file__).with_name('worker.py')
        payload = f'{mode} {repo} {sha}'
        settings = sp.check_output(['git', 'show', sha+':ProjectSettings/ProjectSettings.asset'], text=True)
        if '    Android: '+projects[repo]['id'] not in settings.splitlines():
            parser.error('De Android-ID in de commit wijkt af van de registratie. Controleer Install.ps1.')
        script = Path(__file__).with_name('AutoAndroid.cs')
        if not (home/script.name).is_file() or script.read_bytes() != (home/script.name).read_bytes():
            parser.error('Installeer eerst de actuele AutoAndroid.cs.')
    dev = Path(__file__).with_name('DevVariant.cs')
    if not (home/dev.name).is_file() or dev.read_bytes() != (home/dev.name).read_bytes():
        parser.error('Installeer eerst de actuele DevVariant.cs.')
    queue = home/'queue'
    if not queue.is_dir() or source.read_text() != (home/'worker.py').read_text():
        parser.error('Installeer eerst de actuele bouwtaak.')
    print(root.name, task, payload, flush=True)
    if args.dry_run:
        return
    if sp.check_output(['git','status','--porcelain','--','Assets','Packages','ProjectSettings']):
        parser.error('Niet-gecommitte wijzigingen zouden ontbreken in de APK.')
    if any(queue.glob('*.job')):
        parser.error('Controleer eerst de bestaande wachtrij.')
    pending = queue/f'{time.time_ns()}.tmp'
    pending.write_text(payload)
    job = pending.rename(pending.with_suffix('.job'))
    try:
        sp.run(['schtasks.exe','/Run','/TN',task], check=True)
    except Exception:
        job.rename(job.with_suffix('.failed'))
        raise
    if mode == 'release':
        deadline = time.monotonic() + 3 * 3600
        while job.exists():
            if time.monotonic() > deadline:
                parser.error(f'Controleer de lopende taak in {home / "build.log"}')
            time.sleep(2)
        if job.with_suffix('.failed').exists():
            parser.error(f'Bouw of publicatie mislukt. Zie {home / "build.log"}')
        if task == 'PartyBobs-Android':
            print(f'https://github.com/FlorisP/PartyBobs/releases/download/android-build-{job.stem}/PartyBobs.apk')
        else:
            print(job.with_suffix('.url.txt').read_text().strip())


if __name__ == '__main__':
    main()
