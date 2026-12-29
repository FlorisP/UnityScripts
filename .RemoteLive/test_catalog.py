from pathlib import Path
import tempfile
import unittest
from catalog import discover, start_scene

class Discovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name)
        self.root = self.parent/'Test Game'
        (self.root/'Assets').mkdir(parents=True)
        for name in ['One','Two']:
            (self.root/f'Assets/{name}.unity').touch()
        settings = self.root/'ProjectSettings'
        settings.mkdir()
        (settings/'ProjectVersion.txt').touch()
        self.build = settings/'EditorBuildSettings.asset'
        self.build.write_text('  - enabled: 0\n    path: Assets/One.unity\n  - enabled: 1\n    path: Assets/Two.unity\n')
        self.games = {'party':dict(project='Party Bobs',port=18769)}

    def test_registration(self):
        discover(self.games,self.parent)
        self.assertEqual(len(self.games),1)
        marker = self.root/'RemoteLive.json'
        for config in ['{','{"route":"party"}','{"route":"status"}','{"port":80}']:
            marker.write_text(config)
            discover(self.games,self.parent)
            self.assertEqual(len(self.games),1)
        marker.write_text('{}')
        discover(self.games,self.parent)
        discover(self.games,self.parent)
        self.assertEqual(self.games['testgame']['port'],18770)
        self.assertEqual(start_scene(self.root),'Assets/Two.unity')
        self.build.write_text('  - enabled: 1\n    path: "Assets/One.unity"\n')
        self.assertEqual(start_scene(self.root),'Assets/One.unity')

    def test_fixed_before_automatic(self):
        from shutil import copytree
        fixed = copytree(self.root,self.parent/'Z Game')
        (self.root/'RemoteLive.json').write_text('{}')
        (fixed/'RemoteLive.json').write_text(
            '{"route":"z","port":18769,"copy":"CustomLivePlayer","adapter":"project","landscape":true}')
        games = {}
        discover(games,self.parent)
        self.assertEqual(games['z'],dict(project='Z Game',port=18769,copy='CustomLivePlayer',landscape=True))
        self.assertEqual(games['testgame']['port'],18770)
        self.assertEqual(games['testgame']['adapter'],'touch')

    def test_conflicts(self):
        for config in ['{"port":18769}', '{"copy":"../BadLivePlayer"}', '{"adapter":"other"}']:
            (self.root/'RemoteLive.json').write_text(config)
            discover(self.games,self.parent)
            self.assertEqual(len(self.games),1)

    def test_invalid_scene(self):
        (self.root/'Other.unity').touch()
        for path in ('Assets/../Other.unity','Assets/Missing.unity','Other.unity'):
            self.build.write_text('  - enabled: 1\n    path: '+path)
            with self.assertRaises(ValueError):
                start_scene(self.root)
