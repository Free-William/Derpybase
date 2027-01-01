import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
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

    def test_once(self):
        self.assertEqual(self.check(failure(), failure(), *self.good, enabled=True), 'recovered')
        self.restart.assert_called_once_with()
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
