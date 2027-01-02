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
        policy = dict(h.policy(), restart='yes' if enabled else 'no', require_vram='no')
        result = h.check(self.home, self.api, self.restart, policy)
        self.events = [json.loads(s) for s in (self.home / 'ai-health.jsonl').read_text().splitlines()]
        return result

    def test_gpu_evidence(self):
        rule = dict(h.policy(), restart='yes')
        resident = {'name': 'tiny:1', 'size_vram': 1}
        gpu = {'models': [resident]}
        for ps in [gpu, {'models': []}, {'models': [{'name': 'tiny:1'}]},
                   {'models': [dict(resident, name='tiny:2')]},
                   {'models': [resident, dict(resident, size_vram=0)]},
                   failure(), TimeoutError(), None,
                   *[{'models': [dict(resident, size_vram=v)]}
                     for v in (0, -1, True, '1', None, 0.5)]]:
            with self.subTest(ps=ps):
                api = Mock(side_effect=[self.tags, self.good[0], gpu, self.good[1], ps])
                result = h.check(self.home, api, self.restart, rule)
                self.assertEqual(result, 'ok' if ps is gpu else 'inconclusive')
                self.assertEqual([c.args[0] for c in api.call_args_list],
                                 ['tags', 'generate', 'ps', 'generate', 'ps'])
                self.assertIsNone(api.call_args.args[1])
                last = json.loads((self.home / 'ai-health.jsonl').read_text().splitlines()[-1])
                self.assertEqual(last['passed'], ps is gpu)
                self.restart.assert_not_called()

    def test_nine_correct_cpu_models(self):
        tags = [{'name': 'model:' + str(i)} for i in range(9)]
        for size in (0, 1):
            replies = [{'models': tags}]
            for tag in tags:
                for answer in self.good:
                    replies.extend([answer, {'models': [dict(tag, size_vram=size)]}])
            result = h.check(self.home, Mock(side_effect=replies), self.restart)
            self.assertEqual(result, 'ok' if size else 'inconclusive')
            lines = (self.home / 'ai-health.jsonl').read_text().splitlines()[-18:]
            self.assertEqual([json.loads(line)['flag'] for line in lines],
                             ['pass' if size else 'cpu_only'] * 18)
        self.restart.assert_not_called()

    def test_cpu_after_restart(self):
        cpu = {'models': [{'name': 'tiny:1', 'size_vram': 0}, {'name': 'other', 'size_vram': 1}]}
        api = Mock(side_effect=[self.tags, failure(), failure(), self.good[0], cpu, self.good[1], cpu])
        result = h.check(self.home, api, self.restart, dict(h.policy(), restart='yes'))
        self.assertEqual(result, 'inconclusive')
        self.restart.assert_called_once_with()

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
        self.assertEqual(h.check(self.home, self.api, self.restart, dict(h.policy(), restart='yes', require_vram='no')), 'recovered')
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
        for change in [dict(require_vram='maybe'), dict(repeat_500='1'), dict(remedy='other'), dict(timeout_seconds='-1'),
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
        rule = dict(h.policy(), require_vram='no')
        probes = [dict(row, model=tag) for row, tag in zip(h.rows('ai-probes'), ['tiny', 'other'])]
        api = Mock(side_effect=[{'models': [{'name': 'tiny:latest'}]}, self.good[0]])
        with patch.object(h, 'rows', return_value=probes):
            self.assertEqual(h.check(self.home, api, rule=rule), 'ok')
        body = api.call_args.args[1]
        self.assertIs(body['think'], False)
        self.assertEqual(body['options']['temperature'], 0)
        self.assertEqual(body['prompt'], probes[0]['prompt'])
        # Unidentifiable inventory records alongside a valid model fail closed as inconclusive.
        malformed_api = Mock(side_effect=[{'models': [{}, None, {'name': 'tiny:latest'}]}, self.good[0]])
        with patch.object(h, 'rows', return_value=probes):
            self.assertEqual(h.check(self.home, malformed_api, rule=rule), 'inconclusive')
        self.assertEqual(malformed_api.call_count, 1)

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

    def test_generate_completion_and_error_integrity(self):
        rule = dict(h.policy(), restart='yes')
        gpu = {'models': [{'name': 'tiny:1', 'model': 'tiny:1', 'size': 4000, 'size_vram': 4000}]}
        ok1 = {'model': 'tiny:1', 'response': '5', 'done': True, 'done_reason': 'stop', 'eval_count': 1}
        ok2 = {'model': 'tiny:1', 'response': '7\n', 'done': True, 'done_reason': 'stop', 'eval_count': 2}
        # Clean healthy control (with realistic trailing newline) must pass.
        api = Mock(side_effect=[self.tags, ok1, gpu, ok2, gpu])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'ok')
        self.restart.assert_not_called()

        # Broken responses that previously returned 'ok' (false-healthy):
        cases = [
            ('done_false', dict(ok1, done=False), 'inconclusive', 'incomplete', False),
            ('done_string', dict(ok1, done='true'), 'inconclusive', 'incomplete', False),
            ('done_reason_unload', dict(ok1, done_reason='unload'), 'inconclusive', 'incomplete', False),
            ('done_reason_error', dict(ok1, done_reason='error'), 'inconclusive', 'incomplete', False),
            ('done_reason_length', dict(ok1, response='5' + '\n' * 15, done_reason='length', eval_count=16),
             'escalate', 'truncated', True),
            ('done_reason_length_short', dict(ok1, response='5', done_reason='length', eval_count=16),
             'escalate', 'truncated', True),
            ('http200_error', dict(ok1, error='llama runner process has terminated: exit status 2'),
             'inconclusive', 'api_error', False),
            ('model_mismatch', dict(ok1, model='other:0.6b'), 'inconclusive', 'model_mismatch', False),
            ('eval_count_zero', dict(ok1, eval_count=0), 'inconclusive', 'empty_eval', False),
            ('eval_count_negative', dict(ok1, eval_count=-3), 'inconclusive', 'empty_eval', False),
            ('eval_count_bool', dict(ok1, eval_count=True), 'inconclusive', 'empty_eval', False),
            ('multiline_period', dict(ok1, response='five' + '\n' * 10 + '.'), 'escalate', 'scrambled', True),
            ('control_chars', dict(ok1, response='\x0b\x0c5\x0c'), 'escalate', 'scrambled', True),
            ('double_newline', dict(ok1, response='5\n\n'), 'escalate', 'scrambled', True),
        ]
        for label, bad_reply, expected_state, expected_flag, expect_restart in cases:
            with self.subTest(case=label):
                restart = Mock()
                log_path = self.home / 'ai-health.jsonl'
                if log_path.exists():
                    log_path.unlink()
                gen_calls = [0]

                def dispatch(path, body, timeout, bad=bad_reply):
                    if path == 'tags':
                        return self.tags
                    if path == 'ps':
                        return gpu
                    gen_calls[0] += 1
                    return bad if gen_calls[0] % 2 == 1 else ok2

                api = Mock(side_effect=dispatch)
                result = h.check(self.home, api, restart, rule)
                self.assertEqual(result, expected_state)
                events = [json.loads(line) for line in log_path.read_text().splitlines()]
                self.assertEqual(events[0]['flag'], expected_flag)
                self.assertFalse(events[0]['passed'])
                self.assertEqual(restart.call_count, 1 if expect_restart else 0)

    def test_tags_and_ps_error_and_identity_integrity(self):
        rule = dict(h.policy(), restart='yes')
        tags = {'models': [{'name': 'tiny:1', 'digest': 'sha256:aaaa'}]}
        ok1 = {'model': 'tiny:1', 'response': '5', 'done': True, 'done_reason': 'stop', 'eval_count': 1}
        ok2 = {'model': 'tiny:1', 'response': '7', 'done': True, 'done_reason': 'stop', 'eval_count': 1}
        good_ps = {'models': [{'name': 'tiny:1', 'model': 'tiny:1', 'digest': 'sha256:aaaa',
                               'size': 4000, 'size_vram': 4000}]}
        # Clean control with full Ollama fields passes.
        api = Mock(side_effect=[tags, ok1, good_ps, ok2, good_ps])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'ok')

        # :latest normalization control: bare tag requested vs :latest echoed passes.
        bare_tags = {'models': [{'name': 'tiny', 'digest': 'sha256:aaaa'}]}
        bare_ok1 = dict(ok1, model='tiny:latest')
        bare_ok2 = dict(ok2, model='tiny:latest')
        bare_ps = {'models': [{'name': 'tiny', 'model': 'tiny:latest', 'digest': 'sha256:aaaa',
                               'size': 4000, 'size_vram': 4000}]}
        api = Mock(side_effect=[bare_tags, bare_ok1, bare_ps, bare_ok2, bare_ps])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'ok')

        # Tags HTTP 200 with error field fails closed.
        api = Mock(side_effect=[dict(tags, error='partial inventory failure'), ok1, good_ps, ok2, good_ps])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'inconclusive')
        self.assertEqual(api.call_count, 1)

        # Ambiguous duplicate digests in /api/tags fail closed on VRAM check.
        ambig_tags = {'models': [{'name': 'tiny:1', 'digest': 'sha256:aaaa'},
                                 {'name': 'tiny:1', 'digest': 'sha256:bbbb'}]}
        api = Mock(side_effect=[ambig_tags, ok1, good_ps, ok2, good_ps])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'inconclusive')

        # Corrupt / mismatched / spilled /api/ps entries must not pass.
        bad_ps_cases = [
            ('ps_error', dict(good_ps, error='gpu driver reset'), 'vram_unknown'),
            ('ps_model_mismatch', {'models': [dict(good_ps['models'][0], model='other:1')]}, 'vram_unknown'),
            ('ps_digest_stale', {'models': [dict(good_ps['models'][0], digest='sha256:old')]}, 'vram_unknown'),
            ('ps_digest_missing', {'models': [{'name': 'tiny:1', 'size': 4000, 'size_vram': 4000}]}, 'vram_unknown'),
            ('size_vram_gt_size', {'models': [dict(good_ps['models'][0], size=1000, size_vram=5000)]}, 'vram_unknown'),
            ('size_zero', {'models': [dict(good_ps['models'][0], size=0, size_vram=1)]}, 'vram_unknown'),
            ('size_negative', {'models': [dict(good_ps['models'][0], size=-10, size_vram=1)]}, 'vram_unknown'),
            ('size_bool', {'models': [dict(good_ps['models'][0], size=True, size_vram=1)]}, 'vram_unknown'),
            ('size_str', {'models': [dict(good_ps['models'][0], size='4000', size_vram=4000)]}, 'vram_unknown'),
            ('partial_vram_1pct', {'models': [dict(good_ps['models'][0], size=8000000000, size_vram=80000000)]},
             'partial_vram'),
            ('partial_vram_49pct', {'models': [dict(good_ps['models'][0], size=1000, size_vram=499)]},
             'partial_vram'),
        ]
        for label, bad_ps, expected_flag in bad_ps_cases:
            with self.subTest(ps_case=label):
                log_path = self.home / 'ai-health.jsonl'
                if log_path.exists():
                    log_path.unlink()
                api = Mock(side_effect=[tags, ok1, good_ps, ok2, bad_ps])
                result = h.check(self.home, api, self.restart, rule)
                self.assertEqual(result, 'inconclusive')
                last = json.loads(log_path.read_text().splitlines()[-1])
                self.assertEqual(last['flag'], expected_flag)
                self.assertFalse(last['passed'])

        # Exact min_vram_pct boundary (50% passes with default 50; fails with 51).
        half_ps = {'models': [dict(good_ps['models'][0], size=1000, size_vram=500)]}
        api = Mock(side_effect=[tags, ok1, half_ps, ok2, half_ps])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'ok')
        strict_rule = dict(rule, min_vram_pct='51')
        api = Mock(side_effect=[tags, ok1, half_ps, ok2, half_ps])
        self.assertEqual(h.check(self.home, api, self.restart, strict_rule), 'inconclusive')

    def test_unprobed_model_not_hidden_as_ok(self):
        rule = dict(h.policy(), require_vram='no')
        probes = [dict(h.rows('ai-probes')[0], model='tiny')]
        tags = {'models': [{'name': 'tiny:latest'}, {'name': 'broken:7b'}]}
        api = Mock(side_effect=[tags, self.good[0]])
        with patch.object(h, 'rows', return_value=probes):
            self.assertEqual(h.check(self.home, api, self.restart, rule), 'inconclusive')
        events = [json.loads(line) for line in (self.home / 'ai-health.jsonl').read_text().splitlines()]
        self.assertEqual([(e['model'], e['probe'], e['flag'], e['passed']) for e in events],
                         [('tiny:latest', 'sum', 'pass', True),
                          ('broken:7b', 'coverage', 'unprobed', False)])

    def test_check_validates_explicit_rule_and_flags_rows(self):
        # Passing an unvalidated rule dict to check() must never fail open.
        for bad_change in [dict(require_vram='YES'), dict(repeat_500='0'), dict(min_vram_pct='0'),
                           dict(min_vram_pct='101'), dict(min_vram_pct='abc'), dict(restart='true')]:
            with self.subTest(bad_change=bad_change):
                bad_rule = dict(h.policy(), **bad_change)
                with self.assertRaises(ValueError):
                    h.check(self.home, Mock(), self.restart, bad_rule)

        # Row-driven flag table exists, validates cleanly, and covers every emitted flag.
        table = h.flag_rules()
        self.assertEqual(table['pass']['verdict'], 'pass')
        self.assertEqual(table['scrambled']['verdict'], 'flagged')
        self.assertEqual(table['truncated']['verdict'], 'flagged')
        self.assertEqual(table['server']['stop_phase'], 'yes')
        for flag in ('incomplete', 'api_error', 'model_mismatch', 'empty_eval',
                     'cpu_only', 'partial_vram', 'vram_unknown', 'unprobed', 'empty', 'unknown'):
            self.assertEqual(table[flag]['verdict'], 'inconclusive')
            self.assertEqual(table[flag]['stop_phase'], 'no')

        # Corrupt flag rows fail closed with ValueError.
        base_rows = list(h._read_rows('ai-flags'))
        for bad_rows in [
            base_rows + [base_rows[0]],
            [dict(base_rows[0], verdict='ok'), *base_rows[1:]],
            [dict(base_rows[0], stop_phase='maybe'), *base_rows[1:]],
            [dict(base_rows[0], why=''), *base_rows[1:]],
            base_rows[1:],
        ]:
            with patch.object(h, '_read_rows', return_value=bad_rows):
                with self.assertRaises(ValueError):
                    h.flag_rules()

        # Blank probe model/id/prompt fails validation before any I/O.
        valid_rule = h.policy()
        probe_row = h.rows('ai-probes')[0]
        for field in ('model', 'id', 'prompt'):
            bad_probe = dict(probe_row, **{field: '   '})
            with patch.object(h, 'rows', return_value=[bad_probe]), self.assertRaisesRegex(ValueError, 'Invalid probe'):
                h.check(self.home, Mock(), self.restart, valid_rule)

    def test_reprobe_rejects_broken_recovery_and_healthy_controls(self):
        rule = dict(h.policy(), restart='yes')
        tags = {'models': [{'name': 'tiny:1', 'digest': 'sha256:aaaa'}]}
        ok1 = {'model': 'tiny:1', 'response': ' Five.\r\n', 'done': True, 'done_reason': 'stop',
               'eval_count': 2, 'error': False}
        ok2 = {'model': 'tiny:1', 'response': '\t7\n', 'done': True, 'done_reason': 'stop', 'eval_count': 1}
        good_ps = {'models': [{'name': 'tiny:1', 'model': 'tiny:1', 'digest': 'sha256:aaaa',
                               'size': 4000, 'size_vram': 4000}]}
        # Clean healthy recovery after transient server 500s passes.
        restart = Mock()
        api = Mock(side_effect=[tags, failure(), failure(), ok1, good_ps, ok2, good_ps])
        self.assertEqual(h.check(self.home, api, restart, rule), 'recovered')
        restart.assert_called_once_with()

        # Broken reprobe with 1% GPU spill must NOT report 'recovered'.
        restart = Mock()
        spilled_ps = {'models': [{'name': 'tiny:1', 'model': 'tiny:1', 'digest': 'sha256:aaaa',
                                  'size': 8000000000, 'size_vram': 80000000}]}
        api = Mock(side_effect=[tags, failure(), failure(), ok1, spilled_ps, ok2, spilled_ps])
        self.assertEqual(h.check(self.home, api, restart, rule), 'inconclusive')
        restart.assert_called_once_with()

        # Broken reprobe with done_reason='length' escalates instead of 'recovered'.
        restart = Mock()
        trunc = dict(ok1, done_reason='length', eval_count=16)
        api = Mock(side_effect=[tags, failure(), failure(), trunc, ok2, good_ps])
        self.assertEqual(h.check(self.home, api, restart, rule), 'escalate')
        restart.assert_called_once_with()

        # Non-list /api/tags['models'] (including empty dict/string) logs 'unknown' (not 'empty') and fails closed.
        for bad_models in ('not-a-list', '', {}):
            log_path = self.home / 'ai-health.jsonl'
            if log_path.exists():
                log_path.unlink()
            api = Mock(side_effect=[{'models': bad_models}])
            self.assertEqual(h.check(self.home, api, Mock(), rule), 'inconclusive')
            self.assertEqual(json.loads(log_path.read_text().splitlines()[-1])['flag'], 'unknown')

        # Matches accepts single trailing newline/CRLF/tabs and rejects NUL/NEL/LS/multiline.
        row = h.rows('ai-probes')[0]
        for good in ('5', ' Five. ', '5\n', 'Five.\r\n', '\t5 \n'):
            self.assertTrue(h.matches(good, row), good)
        for bad in ('five\n.', '5\r5', '\x005', '5\u2028', '5\x85', '5\n\n'):
            self.assertFalse(h.matches(bad, row), repr(bad))

    def test_canonical_aliases_and_inventory_evidence_integrity(self):
        rule = dict(h.policy(), restart='yes')
        base_tags = {'models': [{'name': 'tiny', 'digest': 'A'}]}
        ok1 = {'model': 'tiny', 'response': '5', 'done': True}
        ok2 = {'model': 'tiny', 'response': '7', 'done': True}
        base_ps = {'models': [{'name': 'tiny', 'digest': 'A', 'size': 1000, 'size_vram': 500}]}

        # Control: bare name + digest A + 50% GPU passes.
        api = Mock(side_effect=[base_tags, ok1, base_ps, ok2, base_ps])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'ok')
        self.restart.assert_not_called()

        # Positive control: lone equivalent alias in /api/ps with matching digest passes.
        lone_alias_ps = {'models': [{'name': 'tiny:latest', 'model': 'tiny:latest',
                                     'digest': 'A', 'size': 1000, 'size_vram': 500}]}
        api = Mock(side_effect=[base_tags, ok1, lone_alias_ps, ok2, lone_alias_ps])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'ok')

        # Positive control: matching :latest probe row against bare inventory name passes.
        explicit_latest_probes = [dict(h.rows('ai-probes')[0], model='tiny:latest')]
        api = Mock(side_effect=[base_tags, ok1, lone_alias_ps])
        with patch.object(h, 'rows', return_value=explicit_latest_probes):
            self.assertEqual(h.check(self.home, api, self.restart, rule), 'ok')

        # Positive control: tags with matching canonical model field and port-qualified registry name.
        reg_tags = {'models': [{'name': 'localhost:5000/tiny', 'model': 'localhost:5000/tiny:latest', 'digest': 'A'}]}
        reg_ok1 = {'model': 'localhost:5000/tiny:latest', 'response': '5', 'done': True}
        reg_ok2 = {'model': 'localhost:5000/tiny', 'response': '7', 'done': True}
        reg_ps = {'models': [{'name': 'localhost:5000/tiny:latest', 'digest': 'A', 'size': 1000, 'size_vram': 500}]}
        api = Mock(side_effect=[reg_tags, reg_ok1, reg_ps, reg_ok2, reg_ps])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'ok')

        # R1–R5 and adjacent alias / corrupt-evidence regressions (initial + recovery sweeps).
        ps_cases = [
            ('R1_ps_alias_cpu', {'models': [
                {'name': 'tiny', 'digest': 'A', 'size': 1000, 'size_vram': 500},
                {'name': 'tiny:latest', 'digest': 'B', 'size': 1000, 'size_vram': 0},
            ]}),
            ('R1b_ps_two_healthy_aliases', {'models': [
                {'name': 'tiny', 'digest': 'A', 'size': 1000, 'size_vram': 500},
                {'name': 'tiny:latest', 'digest': 'A', 'size': 1000, 'size_vram': 500},
            ]}),
            ('R1c_ps_peer_claims_model', {'models': [
                {'name': 'tiny', 'digest': 'A', 'size': 1000, 'size_vram': 500},
                {'name': 'other', 'model': 'tiny:latest', 'digest': 'B', 'size': 1000, 'size_vram': 0},
            ]}),
            ('R1d_ps_empty_record', {'models': [
                {'name': 'tiny', 'digest': 'A', 'size': 1000, 'size_vram': 500},
                {},
            ]}),
            ('R1e_ps_corrupt_peer_model', {'models': [
                {'name': 'tiny', 'digest': 'A', 'size': 1000, 'size_vram': 500},
                {'name': 'other', 'model': False, 'size': 1000, 'size_vram': 500},
            ]}),
            ('R1f_ps_item_error', {'models': [
                {'name': 'tiny', 'digest': 'A', 'size': 1000, 'size_vram': 500, 'error': 'oom'},
            ]}),
        ]
        for label, bad_ps in ps_cases:
            with self.subTest(initial_ps=label):
                log_path = self.home / 'ai-health.jsonl'
                if log_path.exists():
                    log_path.unlink()
                restart = Mock()
                api = Mock(side_effect=[base_tags, ok1, bad_ps, ok2, bad_ps])
                self.assertEqual(h.check(self.home, api, restart, rule), 'inconclusive')
                restart.assert_not_called()
                events = [json.loads(line) for line in log_path.read_text().splitlines()]
                self.assertEqual([e['flag'] for e in events], ['vram_unknown', 'vram_unknown'])
            with self.subTest(recovery_ps=label):
                restart = Mock()
                api = Mock(side_effect=[base_tags, failure(), failure(), ok1, bad_ps, ok2, bad_ps])
                self.assertEqual(h.check(self.home, api, restart, rule), 'inconclusive')
                restart.assert_called_once_with()

        # Corrupt supplied digest in /api/ps is rejected even when /api/tags omitted digest.
        no_digest_tags = {'models': [{'name': 'tiny'}]}
        bad_ps_digest = {'models': [{'name': 'tiny', 'digest': False, 'size': 1000, 'size_vram': 500}]}
        api = Mock(side_effect=[no_digest_tags, ok1, bad_ps_digest, ok2, bad_ps_digest])
        self.assertEqual(h.check(self.home, api, self.restart, rule), 'inconclusive')
        self.assertEqual(h.residency(Mock(), 'tiny:', 1), 'vram_unknown')
        self.assertEqual(h.residency(Mock(), 'tiny', 1, expected_digest='bad digest'), 'vram_unknown')

        # R2–R5 inventory regressions: rejected without restarting on both initial and recovery sweeps,
        # and also rejected when require_vram='no'.
        tag_cases = [
            ('R2_tags_empty_obj', {'models': [{'name': 'tiny', 'digest': 'A'}, {}]}, 'unknown'),
            ('R2b_tags_none_entry', {'models': [{'name': 'tiny', 'digest': 'A'}, None]}, 'unknown'),
            ('R2c_tags_blank_name', {'models': [{'name': 'tiny', 'digest': 'A'}, {'name': '   '}]}, 'unknown'),
            ('R2d_tags_padded_name', {'models': [{'name': ' tiny ', 'digest': 'A'}]}, 'unknown'),
            ('R2e_tags_empty_tag', {'models': [{'name': 'tiny:', 'digest': 'A'}]}, 'unknown'),
            ('R2f_tags_item_error', {'models': [{'name': 'tiny', 'digest': 'A', 'error': 'corrupt'}]}, 'api_error'),
            ('R3_tags_digest_false', {'models': [{'name': 'tiny', 'digest': False}]}, 'unknown'),
            ('R3b_tags_digest_none', {'models': [{'name': 'tiny', 'digest': None}]}, 'unknown'),
            ('R3c_tags_digest_empty', {'models': [{'name': 'tiny', 'digest': ''}]}, 'unknown'),
            ('R3d_tags_digest_ws', {'models': [{'name': 'tiny', 'digest': ' A '}]}, 'unknown'),
            ('R4_tags_model_other', {'models': [{'name': 'tiny', 'model': 'other', 'digest': 'A'}]}, 'model_mismatch'),
            ('R4b_tags_model_false', {'models': [{'name': 'tiny', 'model': False, 'digest': 'A'}]}, 'model_mismatch'),
            ('R5_tags_alias_digests', {'models': [
                {'name': 'tiny', 'digest': 'A'},
                {'name': 'tiny:latest', 'digest': 'B'},
            ]}, 'unknown'),
            ('R5b_tags_alias_mixed_digest', {'models': [
                {'name': 'tiny', 'digest': 'A'},
                {'name': 'tiny:latest'},
            ]}, 'unknown'),
        ]
        both_healthy_ps = {'models': [
            {'name': 'tiny', 'digest': 'A', 'size': 1000, 'size_vram': 500},
            {'name': 'tiny:latest', 'digest': 'B', 'size': 1000, 'size_vram': 500},
        ]}
        for label, bad_tags, expected_flag in tag_cases:
            for require_vram in ('yes', 'no'):
                with self.subTest(initial_tags=label, require_vram=require_vram):
                    log_path = self.home / 'ai-health.jsonl'
                    if log_path.exists():
                        log_path.unlink()
                    restart = Mock()
                    api = Mock(side_effect=[bad_tags, ok1, both_healthy_ps, ok2, both_healthy_ps])
                    sub_rule = dict(rule, require_vram=require_vram)
                    self.assertEqual(h.check(self.home, api, restart, sub_rule), 'inconclusive')
                    restart.assert_not_called()
                    self.assertEqual(api.call_count, 1)
                    events = [json.loads(line) for line in log_path.read_text().splitlines()]
                    self.assertEqual(events[-1]['flag'], expected_flag)
                    self.assertFalse(events[-1]['passed'])
            with self.subTest(recovery_tags=label):
                restart = Mock()
                api = Mock(side_effect=[failure(), failure(), bad_tags, ok1, both_healthy_ps, ok2, both_healthy_ps])
                self.assertEqual(h.check(self.home, api, restart, rule), 'inconclusive')
                restart.assert_called_once_with()
                self.assertEqual(api.call_count, 3)

        # Invalid probe model name (trailing colon / whitespace) fails validation before any I/O.
        for bad_model in ('tiny:', ' tiny ', ':latest'):
            bad_probe = dict(h.rows('ai-probes')[0], model=bad_model)
            with patch.object(h, 'rows', return_value=[bad_probe]), self.assertRaisesRegex(ValueError, 'Invalid probe'):
                h.check(self.home, Mock(), self.restart, rule)


if __name__ == '__main__':
    unittest.main()
