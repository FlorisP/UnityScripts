"""Queue one explicitly requested Android build from the game root."""
import argparse, json, os, subprocess as sp, time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--release', action='store_true', help='Publish Party Bobs to GitHub')
    args = parser.parse_args()
    root = Path.cwd()
    home = Path(os.environ['LOCALAPPDATA'])/'UnityAutoAndroid'
    sha = sp.check_output(['git', 'rev-parse', '--verify', 'HEAD^{commit}'], text=True).strip()
    if root == Path(__file__).resolve().parents[2]/'Party Bobs':
        home = root/'Build/ApkAutomation'
        task = 'PartyBobs-Android'
        source = root/'Assets/+PartyBobs/.android/worker.py'
        if args.release and sha != sp.check_output(['git','rev-parse','origin/main'], text=True).strip():
            parser.error('Controleer eerst of HEAD op origin/main staat.')
        mode = 'release' if args.release else 'local'
        payload = f'{mode} {sha}'
    else:
        if args.release:
            parser.error('Deze taak ondersteunt alleen lokale tests.')
        projects = json.loads((home/'projects.json').read_text())
        repo, = [name for name,c in projects.items() if Path(c['root']) == root]
        task = 'Unity-AutoAndroid'
        source = Path(__file__).with_name('worker.py')
        payload = f'{repo} {sha}'
    queue = home/'queue'
    if not queue.is_dir() or source.read_text() != (home/'worker.py').read_text():
        parser.error('Installeer eerst de actuele bouwtaak.')
    print(root.name, task, payload)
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


if __name__ == '__main__':
    main()
