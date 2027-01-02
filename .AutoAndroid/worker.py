import hashlib, json, logging, os, re, shutil, subprocess as sp, tarfile, tempfile, time
from pathlib import Path

home = Path(__file__).resolve().parent
git = r'C:\Program Files\Git\cmd\git.exe'
os.environ.update(GIT_TERMINAL_PROMPT='0', GCM_INTERACTIVE='never', GIT_LFS_SKIP_SMUDGE='0')


def prepare(root, config, sha):
    cache = root/'Library/AutoAndroid'
    cache.mkdir(parents=True, exist_ok=True)
    marker = cache/'.managed'
    if cache.resolve() != cache or (any(cache.iterdir()) and not marker.is_file()):
        raise RuntimeError('Onbekende bouwmap')
    marker.touch()
    folders = ('Assets', 'Packages', 'ProjectSettings')
    with tempfile.TemporaryFile() as f:
        sp.run([git, 'archive', '--format=tar', sha, *folders], cwd=root, stdout=f, check=True)
        for folder in folders:
            dest = cache/folder
            if dest.exists():
                if dest.resolve() != dest:
                    raise RuntimeError(dest)
                shutil.rmtree(dest)
        f.seek(0)
        with tarfile.open(fileobj=f) as archive:
            for entry in archive:
                if not (entry.isfile() or entry.isdir()):
                    raise ValueError(entry.name)
                archive.extract(entry, cache, filter='data')
    ignore = shutil.ignore_patterns('.git', '.Privacy', '.RemoteLive', '.AutoAndroid')
    for local in config['local']:
        shutil.copytree(root/local, cache/local, ignore=ignore)
    editor = cache/'Assets/Editor'
    editor.mkdir(exist_ok=True)
    for name in ('AutoAndroid.cs', 'DevVariant.cs'):
        shutil.copyfile(home/name, editor/name)
    return cache


def build(root, config, sha):
    cache = prepare(root, config, sha)
    version = (cache/'ProjectSettings/ProjectVersion.txt').read_text().split()[1]
    if not re.fullmatch(r'\d+\.\d+\.\d+f\d+', version):
        raise ValueError(version)
    editor = Path('C:/Program Files/Unity/Hub/Editor')/version/'Editor'
    android = editor/'Data/PlaybackEngines/AndroidPlayer'
    tools = android/'SDK/build-tools/36.0.0'
    output = root/'Build/Android'
    output.mkdir(parents=True, exist_ok=True)
    apk = cache/'Auto.apk'
    apk.unlink(missing_ok=True)
    code = str(int(time.time()) - 1600000000)
    env = dict(os.environ, AUTO_ID=config['id'], AUTO_VERSION=code, AUTO_APK=str(apk),
               GRADLE_OPTS='-Dorg.gradle.daemon=false')
    sp.run([editor/'Unity.exe', '-batchmode', '-nographics', '-quit', '-buildTarget', 'Android',
            '-projectPath', cache, '-executeMethod', 'AutoAndroid.Build', '-logFile', output/'Unity.log'],
           env=env, check=True, timeout=7200)
    cert = sp.check_output([android/'OpenJDK/bin/java.exe', '-jar', tools/'lib/apksigner.jar',
                            'verify', '--print-certs', apk]).decode()
    if 'Signer #1 certificate SHA-256 digest: ' + config['cert'] not in cert.splitlines():
        raise ValueError('Onverwacht certificaat')
    info = sp.check_output([tools/'aapt.exe', 'dump', 'badging', apk])
    if not info.startswith(f"package: name='{config['id'].lower()}.dev' versionCode='{code}'".encode()):
        raise ValueError('Onverwachte package of versie')
    if f"application-label:'{root.name}'".encode() not in info.splitlines():
        raise ValueError('Afwijkende appnaam')
    return apk.replace(output/(config['repo'] + '.apk')), code


def github(root, repo):
    """Keep credentials off the command line and use Windows certificate validation."""
    name = 'FlorisP/' + repo
    cred = sp.check_output([git, 'credential', 'fill'], cwd=root,
        input=f'protocol=https\nhost=github.com\npath={name}.git\n\n'.encode())
    token = next(line[9:] for line in cred.decode().splitlines() if line.startswith('password='))

    def api(path, method='GET', data=None, download=False):
        upload = isinstance(data, Path)
        host = 'uploads' if upload else 'api'
        url = f'https://{host}.github.com/repos/{name}{path}'
        args = [r'C:\Windows\System32\curl.exe', '-q', '--fail', '--silent', '--show-error',
                '--max-time', '300', '--header', '@-', '--request', method, url]
        accept = 'application/octet-stream' if download else 'application/vnd.github+json'
        headers = f'Authorization: Bearer {token}\nAccept: {accept}\n'
        if upload:
            args.extend(['--upload-file', str(data)])
            headers += 'Content-Type: application/vnd.android.package-archive\n'
        elif data is not None:
            args.extend(['--data-raw', json.dumps(data)])
            headers += 'Content-Type: application/json\n'
        if download:
            args.extend(['--location', '--proto-redir', '=https'])
        result = sp.run(args, input=headers.encode(), capture_output=True, creationflags=sp.CREATE_NO_WINDOW)
        if result.returncode:
            raise RuntimeError(f'GitHub {method} {path}: curl {result.returncode}')
        return result.stdout if download else json.loads(result.stdout)
    return api


def check_target(api, repo, sha):
    info = api('')
    if info['full_name'] != 'FlorisP/' + repo or not info['private']:
        raise ValueError('Alleen de eigen private spelrepository is toegestaan')
    if api('/commits/main')['sha'] != sha:
        raise ValueError('De bouwcommit staat niet meer bovenaan main')


def publish(api, repo, sha, apk, code):
    check_target(api, repo, sha)
    tag = 'android-' + code
    digest = 'sha256:' + hashlib.sha256(apk.read_bytes()).hexdigest()
    release = api('/releases', 'POST', dict(tag_name=tag, target_commitish=sha, draft=True,
        name=f'{repo} DEV Android {code}', body=f'Android ARM64 · {sha}\n\n{digest}'))
    path = '/releases/' + str(release['id'])
    asset = api(path + '/assets?name=' + apk.name, 'POST', apk)
    if asset['state'] != 'uploaded' or asset['digest'] != digest or asset['size'] != apk.stat().st_size:
        raise ValueError('Upload wijkt af van de gecontroleerde APK')
    check_target(api, repo, sha)
    api(path, 'PATCH', dict(draft=False, make_latest='true'))
    if api('/git/ref/tags/' + tag)['object']['sha'] != sha:
        raise ValueError('Onjuiste releasecommit')
    published = api('/releases/tags/' + tag)
    item, = [a for a in published['assets'] if a['id'] == asset['id']]
    url = f'https://github.com/FlorisP/{repo}/releases/download/{tag}/{apk.name}'
    if published['draft'] or item['browser_download_url'] != url:
        raise ValueError('Controleer de downloadlink')
    data = api('/releases/assets/' + str(asset['id']), download=True)
    if 'sha256:' + hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Download wijkt af van de gecontroleerde APK')
    logging.info('Ready %s %s', url, digest)
    return url


def run():
    logging.basicConfig(filename=home/'build.log', level=logging.INFO, format='%(asctime)s %(message)s')
    projects = json.loads((home/'projects.json').read_text())
    for job in sorted((home/'queue').glob('*.job')):
        try:
            mode, repo, sha = job.read_text().split()
            if mode not in ('local', 'release') or not re.fullmatch(r'[\w-]+', repo):
                raise ValueError('Ongeldige bouwopdracht')
            config = projects[repo]
            if not re.fullmatch('[a-f0-9]{40}', sha):
                raise ValueError(sha)
            logging.info('Start %s %s', repo, sha)
            root = Path(config['root'])
            if config['repo'] != repo:
                raise ValueError('Onjuiste registratie')
            if mode == 'release':
                api = github(root, repo)
                check_target(api, repo, sha)
            apk, code = build(root, config, sha)
            if mode == 'release':
                url = publish(api, repo, sha, apk, code)
                job.with_suffix('.url.txt').write_text(url)
            logging.info('OK %s %s', repo, sha)
            job.unlink()
        except Exception:
            logging.exception('Fout %s', job)
            job.rename(job.with_suffix('.failed'))


if __name__ == '__main__':
    run()
