import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import ai_health as h


def failure(code=500):
    return HTTPError('local', code, 'fake', {}, None)


class Health(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.restart = Mock()
        self.tags = {'models': [{'name': 'tiny:1'}, {'name': 'tiny:1'}]}
        self.good = [{'response': ' Five. '}, {'response': '7'}]

    def check(self, *responses, enabled=False):
        self.api = Mock(side_effect=[self.tags, *responses])
        policy = dict(h.policy(), restart='yes') if enabled else h.policy()
        result = h.check(self.home, self.api, self.restart, policy)
        self.events = [json.loads(s) for s in (self.home / 'ai-health.jsonl').read_text().splitlines()]
        return result

    def test_off(self):
        self.assertEqual(self.check({'response': 'five salad'}, failure(), failure()), 'flagged')
        self.assertEqual([e['flag'] for e in self.events], ['scrambled', 'http_500', 'server'])
        self.restart.assert_not_called()

    def test_runner_residency(self):
        self.assertEqual(self.check(*self.good), 'ok')
        for call in self.api.call_args_list[1:]:
            self.assertNotIn('keep_alive', call.args[1])
        self.assertEqual(self.check(failure(), failure(), *self.good, enabled=True), 'recovered')
        calls = self.api.call_args_list[1:]
        self.assertEqual([c.args[1].get('keep_alive') for c in calls], ['5s', '5s', None, None])
        self.assertEqual(h.policy()['initial_keep_alive'], '5s')

    def test_oversize(self):
        with patch.object(h.http.client, 'HTTPConnection') as client:
            conn = client.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{}' + b' ' * (4 * 1024 * 1024 - 1)
            with self.assertRaisesRegex(ValueError, 'Oversize'):
                h.local('tags', None, 1)
            response.read.assert_called_once_with(4 * 1024 * 1024 + 1)
            conn.close.assert_called_once_with()

    def test_once(self):
        self.assertEqual(self.check(failure(), failure(), *self.good, enabled=True), 'recovered')
        self.restart.assert_called_once_with()
        self.assertEqual([e['phase'] for e in self.events[-2:]], ['reprobe'] * 2)
        self.assertTrue(all(e['passed'] for e in self.events[-2:]))

    def test_still_bad(self):
        bad = [{'response': 'Six'}, {'response': '7'}]
        self.assertEqual(self.check(*bad, *bad, enabled=True), 'escalate')
        self.restart.assert_called_once_with()

    def test_transient(self):
        self.assertEqual(self.check(failure(), *self.good, enabled=True), 'ok')
        self.restart.assert_not_called()

    def test_models(self):
        self.tags['models'].append({'name': 'other'})
        self.assertEqual(self.check(*self.good, *self.good), 'ok')
        self.assertEqual([e['model'] for e in self.events], ['tiny:1']*2 + ['other']*2)

    def test_transport(self):
        self.assertEqual(self.check(TimeoutError(), failure(400), enabled=True), 'inconclusive')
        self.restart.assert_not_called()

    def test_inventory_failure(self):
        self.api = Mock(side_effect=[failure(), failure(), self.tags, *self.good])
        self.assertEqual(h.check(self.home, self.api, self.restart, dict(h.policy(), restart='yes')), 'recovered')
        self.restart.assert_called_once_with()

    def test_refused(self):
        self.restart.side_effect = OSError()
        self.assertEqual(self.check(failure(), failure(), enabled=True), 'restart_failed')
        self.restart.assert_called_once_with()
        self.assertEqual(self.api.call_count, 3)

    def test_schedule(self):
        with unittest.mock.patch.object(h, 'check', return_value='ok') as check:
            self.assertEqual(h.tick(self.home), 'disabled')
            check.assert_not_called()
            with unittest.mock.patch.object(h, 'policy', return_value=dict(h.policy(), monitor='yes')):
                self.assertEqual(h.tick(self.home), 'ok')
                self.assertEqual(h.tick(self.home), 'waiting')
            check.assert_called_once()

    def test_no_inventory(self):
        self.tags = {'models': []}
        self.assertEqual(self.check(enabled=True), 'inconclusive')
        self.restart.assert_not_called()


    def test_bad_policy(self):
        for change in [dict(repeat_500='1'), dict(remedy='other'), dict(timeout_seconds='-1'),
                       dict(interval_seconds='0'), dict(restart='maybe'), dict(initial_keep_alive='1h'), dict(notify='escalte')]:
            with patch.object(h, 'rows', return_value=[dict(h.policy(), **change)]):
                with self.assertRaises(ValueError):
                    h.policy()

    def test_probe_validation(self):
        row = dict(h.rows('ai-probes')[0], expected=' Five | 5 ')
        self.assertTrue(h.matches('FIVE.', row))
        rule = h.policy()
        for change in [dict(expected=''), dict(expected='5|.'), dict(tolerance='other')]:
            bad = dict(row, **change)
            with self.assertRaises(ValueError):
                h.matches('.', bad)
            with patch.object(h, 'rows', return_value=[bad]), self.assertRaises(ValueError):
                h.check(self.home, self.restart, rule=rule)
        self.restart.assert_not_called()

    def test_storm(self):
        self.tags['models'].extend({'name': str(i)} for i in range(9))
        self.assertEqual(self.check(failure(), failure()), 'flagged')
        self.assertEqual(self.api.call_count, 3)

    def test_filter_and_options(self):
        rule = h.policy()
        probes = [dict(row, model=tag) for row, tag in zip(h.rows('ai-probes'), ['tiny', 'other'])]
        api = Mock(side_effect=[{'models': [{}, None, {'name': 'tiny:latest'}]}, self.good[0]])
        with patch.object(h, 'rows', return_value=probes):
            self.assertEqual(h.check(self.home, api, rule=rule), 'ok')
        body = api.call_args.args[1]
        self.assertIs(body['think'], False)
        self.assertEqual(body['options']['temperature'], 0)
        self.assertEqual(body['prompt'], probes[0]['prompt'])

    def test_notice_and_clock(self):
        rule = dict(h.policy(), monitor='yes', restart='yes', interval_seconds='10')
        notice = Mock()
        with patch.object(h, 'policy', return_value=rule), patch.object(h, 'restart_user') as restart, \
                patch.object(h, 'local', side_effect=[self.tags, failure(), failure(), failure(), failure()]):
            self.assertEqual(h.tick(self.home, notice, 100), 'escalate')
            restart.assert_called_once_with()
            self.assertEqual(h.tick(self.home, notice, 109), 'waiting')
            with patch.object(h, 'check', side_effect=['escalate', 'ok', 'escalate', RuntimeError()]):
                for t in [110, 120, 130]:
                    h.tick(self.home, notice, t)
                stamp = self.home / 'ai-health.last'
                self.assertEqual(stamp.read_text(), 'escalate')
                self.assertEqual(notice.call_count, 2)
                with self.assertRaises(RuntimeError):
                    h.tick(self.home, notice, 140)
                self.assertEqual(stamp.stat().st_mtime, 130)

    def test_retry_notice_only(self):
        rule = dict(h.policy(), monitor='yes')
        notice = Mock(side_effect=[OSError(), None])
        with patch.object(h, 'policy', return_value=rule), patch.object(h, 'check', return_value='restart_failed') as run:
            with self.assertRaises(OSError):
                h.tick(self.home, notice, 100)
            for now in (101, 102):
                self.assertEqual(h.tick(self.home, notice, now), 'waiting')
            run.assert_called_once()
            self.assertEqual(notice.call_count, 2)

    def test_fake_http(self):
        def reply(code, data):
            response = Mock(status=code)
            response.read.return_value = json.dumps(data).encode()
            return response

        with unittest.mock.patch.object(h.http.client, 'HTTPConnection') as client:
            conn = client.return_value
            conn.getresponse.side_effect = [reply(200, self.tags), reply(200, {'response': 'word salad'}),
                                            reply(500, {}), reply(500, {})]
            self.assertEqual(h.check(self.home, restart=self.restart), 'flagged')
            self.restart.assert_not_called()
            self.assertEqual(conn.close.call_count, 4)
            calls = conn.request.call_args_list
            self.assertEqual(calls[0].args[:2], ('GET', '/api/tags'))
            for call in calls[1:]:
                self.assertEqual(call.args[:2], ('POST', '/api/generate'))
                self.assertEqual(json.loads(call.args[2])['model'], 'tiny:1')
            self.assertNotIn('word salad', (self.home / 'ai-health.jsonl').read_text())


if __name__ == '__main__':
    unittest.main()
