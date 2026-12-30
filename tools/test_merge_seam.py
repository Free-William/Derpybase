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
        self.merge_fixture(False)

    def test_divergent_seals_refuse_before_writes(self):
        self.merge_fixture(True)

    def merge_fixture(self, divergent):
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
            for f in ('merge_seam.py', 'merge_seams.csv', 'manifest_inputs.py', 'regen_bundles.py'):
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
                if branch == "incoming" and not divergent:
                    git("restore", "modules/forks/rows/seals.csv")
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
            if divergent:
                run(*cmd, "--write", ok=False)
                self.assertEqual(path.read_bytes(), before)
                return
            run(*cmd)
            self.assertEqual(path.read_bytes(), before)
            run(*cmd, '--write')
            self.assertTrue(path.read_text().endswith('target,2\nincoming,2\n'))
            self.assertEqual(manifest.read_text().count(' *modules/determinism/rows/wins.csv\n'), 1)
            run(sys.executable, 'modules/forks/forks.py', 'check')
            self.assertIn('fork:incoming', (mod / 'rows/log.csv').read_text())
            self.assertIn('wins.csv', git('ls-files', '-u'))

    def test_manifest_only(self):
        for scenario in ("sparse", "layout", "dirty", "full"):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory(dir=seam.ROOT) as tmp:
                root = Path(tmp)

                def git(*args, ok=True):
                    result = subprocess.run(["git", *args], cwd=root, capture_output=True)
                    self.assertEqual(result.returncode == 0, ok, result.stderr)
                    return result.stdout

                git("init", "-b", "target")
                git("config", "user.name", "Fixture")
                git("config", "user.email", "fixture@example.invalid")
                for folder, names in [
                    ("tools", ("merge_seam.py", "merge_seams.csv", "manifest_inputs.py", "regen_bundles.py")),
                    ("modules/forks", ("forks.py",)),
                    ("semantic-layer/ux/pagekit", ("pagekit.py",)),
                ]:
                    (root / folder).mkdir(parents=True)
                    for name in names:
                        shutil.copy(seam.ROOT / folder / name, root / folder)
                (root / "extra").mkdir()
                (root / "extra/café").write_bytes(b"tracked")
                (root / "sample").write_bytes(b"fresh")
                template = b"## Sources\n```\n```\n<!-- FILE: sample -->\n\n## File: `sample`\n\nold\n"
                bundles = [root / ("DERPYBASE-" + n + ".md") for n in ("ALL-IN-ONE", "ESSENTIALS")]
                for bundle in bundles:
                    bundle.write_bytes(template)
                manifest = root / "PUBLISHED-FILES.sha256"
                manifest.write_bytes(b"base")
                git("add", ".")
                git("commit", "-m", "base")
                git("switch", "-c", "incoming")
                if scenario == "layout":
                    bundles[0].write_bytes(b"# New heading\n" + template)
                manifest.write_bytes(b"incoming")
                git("commit", "-am", "incoming")
                git("switch", "target")
                manifest.write_bytes(b"target")
                git("commit", "-am", "target")
                if scenario == "sparse":
                    git("sparse-checkout", "set", "--cone", "tools", "modules", "semantic-layer")
                git("merge", "incoming", ok=False)
                if scenario == "dirty":
                    (root / "sample").write_bytes(b"unrelated edit")
                outputs = [manifest, *bundles]
                before = [p.read_bytes() for p in outputs]
                for args in ([], ["--write"]):
                    r = subprocess.run([sys.executable, "tools/merge_seam.py", *args],
                                       cwd=root, capture_output=True)
                    self.assertEqual(r.returncode == 0, scenario == "full", r.stderr)
                    if scenario != "full" or not args:
                        self.assertEqual([p.read_bytes() for p in outputs], before)
                    if scenario != "full":
                        self.assertIn(b"missing tracked input" if scenario == "sparse"
                                      else b"unstaged edits" if scenario == "dirty" else b"bundle layout changed", r.stderr + r.stdout)
                if scenario == "sparse":
                    r = subprocess.run([sys.executable, "tools/regen_bundles.py"], cwd=root, capture_output=True)
                    self.assertIn(b"missing tracked input", r.stderr)
                    self.assertEqual([p.read_bytes() for p in outputs], before)
                if scenario == "full":
                    expected = set(git("ls-files", "-z").split(b"\0")) - {b"", manifest.name.encode()}
                    self.assertEqual([line[66:] for line in manifest.read_bytes().splitlines()], sorted(expected))
                    for bundle in bundles:
                        self.assertEqual(bundle.read_bytes(), template.replace(b"old", b"fresh"))

    def test_untracked_input_is_refused(self):
        """PR 1206 round 10 (Codex): round 9 ran regen_bundles.py before git-adding kernel/rows/audience-refs.csv, and
        the manifest is built from git ls-files, so the new file was left out of PUBLISHED-FILES.sha256 with no error. A
        file in the tree that is neither tracked nor ignored is refused before anything is written; once added, it is
        listed."""
        with tempfile.TemporaryDirectory(dir=seam.ROOT) as tmp:
            root = Path(tmp)

            def git(*args):
                return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout
            git("init", "-b", "target")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            (root / "tools").mkdir()
            for name in ("manifest_inputs.py", "regen_bundles.py"):
                shutil.copy(seam.ROOT / "tools" / name, root / "tools")
            template = b"## Sources\n```\n```\n<!-- FILE: sample -->\n\n## File: `sample`\n\nold\n"
            for n in ("ALL-IN-ONE", "ESSENTIALS"):
                (root / ("DERPYBASE-" + n + ".md")).write_bytes(template)
            (root / "sample").write_bytes(b"fresh")
            (root / ".gitignore").write_bytes(b"scratch/\n")
            manifest = root / "PUBLISHED-FILES.sha256"
            manifest.write_bytes(b"base")
            git("add", ".")
            git("commit", "-m", "base")
            (root / "scratch").mkdir()
            (root / "scratch/ignored.txt").write_bytes(b"ignored")
            (root / "rows").mkdir()
            (root / "rows/new.csv").write_bytes(b"a,b\n")
            before = manifest.read_bytes()
            r = subprocess.run([sys.executable, "tools/regen_bundles.py"], cwd=root, capture_output=True)
            self.assertNotEqual(r.returncode, 0, r.stdout)
            self.assertIn(b"untracked input: rows/new.csv", r.stderr)
            self.assertEqual(manifest.read_bytes(), before)
            git("add", "rows/new.csv")
            r = subprocess.run([sys.executable, "tools/regen_bundles.py"], cwd=root, capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            listed = [line[66:] for line in manifest.read_bytes().splitlines()]
            self.assertIn(b"rows/new.csv", listed)
            self.assertNotIn(b"scratch/ignored.txt", listed)

    def test_invalid_additions_on_either_parent(self):
        log = [seam.forks.LOG_HEAD]
        bad = ['2026-12-24T00:00:00Z', 'test', 'fork:ghost/bad-opt', 'bogus_attr', 'nonsense']
        for left, right in [(log + [bad], log), (log, log + [bad])]:
            with self.assertRaisesRegex(seam.forks.Refused, 'bogus_attr'):
                seam.history([log, left, right], [[['rows', 'sha256']]] * 3)

    def test_overlap(self):
        log = [seam.forks.LOG_HEAD]
        row = ['2026-12-24T00:00:00Z', 'test', 'fork:a', 'ask', 'Why?']
        seals = [[['rows', 'sha256']]] * 3
        with self.assertRaisesRegex(ValueError, 'same decision'):
            seam.history([log, log + [row], log + [row]], seals)


if __name__ == '__main__':
    unittest.main()
