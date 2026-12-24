import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import merge_seam as seam


class Merge(unittest.TestCase):
    def test_key(self):
        base = b'id,x\na,1\n'
        one = base + b'b,"a,\r\nb"\n'
        two = base + b'c,3\n'
        self.assertEqual(seam.append([base, one, two], 'id'), one + b'c,3\n')
        self.assertEqual(seam.append([base, one, one], 'id'), one)
        for bad in (base + b'b,2\n', base + b'a,1\n', b'id,x\n', b'id,y\na,1\n',
                    base + b'd\n', base + b',0\n', base + b'd,"bad'):
            with self.assertRaises((ValueError, csv.Error)):
                seam.append([base, one, bad], 'id')

    def test_git(self):
        with tempfile.TemporaryDirectory(dir=seam.ROOT) as tmp:
            root = Path(tmp)
            def run(*args, ok=True):
                result = subprocess.run(args, cwd=root, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, ok, result.stderr)
                return result.stdout
            def git(*args, **kw):
                return run('git', *args, **kw)
            git('init', '-b', 'target')
            git('config', 'user.name', 'Fixture')
            git('config', 'user.email', 'fixture@example.invalid')
            (root / 'tools').mkdir()
            for f in ('merge_seam.py', 'merge_seams.csv', 'regen_bundles.py'):
                shutil.copy(seam.ROOT / 'tools' / f, root / 'tools')
            mod = root / 'modules/forks'
            mod.mkdir(parents=True)
            for f in ('forks.py', 'page.html'):
                shutil.copy(seam.ROOT / 'modules/forks' / f, mod)
            shutil.copytree(seam.ROOT / 'modules/forks/rows', mod / 'rows')
            kit = "semantic-layer/ux/pagekit"
            shutil.copytree(seam.ROOT / kit, root / kit)
            run(sys.executable, "modules/forks/forks.py", "build")
            path = root / 'modules/determinism/rows/wins.csv'
            path.parent.mkdir(parents=True)
            path.write_text('id,x\na,1\n')
            for name in ('DERPYBASE-ALL-IN-ONE.md', 'DERPYBASE-ESSENTIALS.md'):
                (root / name).write_text('## Sources\n```\n```\n<!-- FILE: sample -->\n\n## File: `sample`\n\ninitial\n')
            (root / 'sample').write_text('initial\n')
            manifest = root / 'PUBLISHED-FILES.sha256'
            manifest.write_text('initial\n')
            unknown = root / 'other'
            unknown.write_text('initial\n')
            git('add', '.')
            git('commit', '-m', 'base')
            git('branch', 'incoming')
            for branch in ('incoming', 'target'):
                git('switch', branch)
                with path.open('a') as f:
                    f.write(branch + ',2\n')
                with (mod / 'rows/log.csv').open('a') as f:
                    f.write(f'2026-12-24T00:00:00Z,test,fork:{branch},ask,Why?\n')
                run(sys.executable, 'modules/forks/forks.py', 'build')
                for bundle in root.glob("DERPYBASE-*.md"):
                    bundle.write_text(bundle.read_text().replace("initial", branch))
                for f in (unknown, manifest):
                    f.write_text(branch)
                git('commit', '-am', branch)
            git('merge', 'incoming', ok=False)
            cmd = [sys.executable, 'tools/merge_seam.py']
            before = path.read_bytes()
            run(*cmd, '--write', ok=False)
            self.assertEqual(path.read_bytes(), before)
            git('checkout', '--ours', 'other')
            git('add', 'other')
            run(*cmd)
            self.assertEqual(path.read_bytes(), before)
            run(*cmd, '--write')
            self.assertTrue(path.read_text().endswith('target,2\nincoming,2\n'))
            self.assertEqual(manifest.read_text().count(' *modules/determinism/rows/wins.csv\n'), 1)
            run(sys.executable, 'modules/forks/forks.py', 'check')
            self.assertIn('fork:incoming', (mod / 'rows/log.csv').read_text())
            self.assertIn('wins.csv', git('ls-files', '-u'))

    def test_overlap(self):
        log = [seam.forks.LOG_HEAD]
        row = ['2026-12-24T00:00:00Z', 'test', 'fork:a', 'ask', 'Why?']
        seals = [[['rows', 'sha256']]] * 3
        with self.assertRaisesRegex(ValueError, 'same decision'):
            seam.history([log, log + [row], log + [row]], seals)


if __name__ == '__main__':
    unittest.main()
