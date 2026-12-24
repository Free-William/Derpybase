import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import connect
import mirror


class Blind(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.repo = self.work / '.derpy/repo-mirror.git'
        self.roster = self.work / 'blind-jobs.csv'
        self.roster.write_text('job,participant,branch\nr,a,box/a\nr,a-b,box/b\n')
        self.one = self.work / 'one'
        self.two = self.work / 'two'
        self.one.write_bytes(b'a\r\n')
        self.two.write_bytes(b'bc')
        self.args = ['r', str(self.one), '--from', 'a']

    def sync(self):
        rows = connect.team_rows()
        root = self.work / 'shared'
        connect._team_out({}, rows, self.work / 'team-out', root, self.work / 'local')
        connect._team_in(rows, {}, root, self.work / 'team')

    def test_case_and_pending(self):
        original = self.roster.read_text()
        for branch in ('Master', 'box/A'):
            self.roster.write_text(original.replace('box/b', branch))
            with self.assertRaises(ValueError):
                mirror.rounds(self.work)
        self.roster.write_text(original)
        dest = mirror.receipt_path(self.work, 'r', mirror.rounds(self.work)['r'], 'a', out=True)
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b'pending')
        with self.assertRaises(FileExistsError):
            mirror.seal(self.work, self.args)
        self.assertFalse((self.work / '.derpy' / dest.name).exists())
        self.assertEqual(dest.read_bytes(), b'pending')

    def test_manifest(self):
        self.assertEqual(mirror.commitment(self.work, [self.one, self.two]),
                         mirror.commitment(self.work, [self.two, self.one]))
        before = mirror.commitment(self.work, [self.one])
        self.one.write_bytes(b'a\n')
        self.assertNotEqual(before, mirror.commitment(self.work, [self.one]))
        with self.assertRaises(ValueError):
            mirror.commitment(self.work, [self.one, self.one])
        with self.assertRaises(ValueError):
            mirror.commitment(self.work, [__file__])

    def test_round(self):
        self.repo.mkdir(parents=True)
        (self.repo / 'HEAD').touch()
        with patch.object(mirror, 'mirror_heads', return_value={'box/b': ('x', 1), 'master': ('y', 2)}):
            self.assertEqual(mirror.list_refs(self.repo), [('master', 'y', 2)])
        with self.assertRaisesRegex(ValueError, 'held'):
            mirror.clone_repo(self.repo, self.work / 'new', 'box/b')
        with self.assertRaisesRegex(ValueError, 'held'):
            mirror.fetch_ref(self.repo, self.work, 'box/B')
        connect.mirror_seal(self.work, self.args)
        with self.assertRaises(FileExistsError):
            mirror.seal(self.work, self.args)
        self.sync()
        with self.assertRaises(FileNotFoundError):
            mirror.seal(self.work, self.args + ['--reveal'])
        mirror.seal(self.work, ['r', str(self.two), '--from', 'a-b'])
        self.sync()
        self.assertTrue(mirror.blocked(self.repo))
        self.one.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'changed'):
            mirror.seal(self.work, self.args + ['--reveal'])
        self.one.write_bytes(b'a\r\n')
        mirror.seal(self.work, self.args + ['--reveal'])
        self.assertFalse(mirror.blocked(self.repo))
        peer = next((self.work / 'team' / mirror.SEAL_FOLDER).glob('seal-a-b-*'))
        peer.write_text('bad')
        self.assertTrue(mirror.blocked(self.repo))

    def test_invalid_roster(self):
        self.roster.write_text('job,participant,branch\nr,a,box/a\nr,a,box/b\n')
        with self.assertRaises(ValueError):
            mirror.guard(self.repo, 'box/b')
