# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the minions' Groovy run. python3 test_minions.py (needs node + Playwright, as the gate does)."""
import json, os, shutil, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402

TALK = os.path.join(run.RECEIPT, 'talk', 'steps')


class Fake(BaseHTTPRequestHandler):
    """An OpenAI-shaped model: first reply is prose, then a refused answer, then the talk run's own answer."""
    replies = []
    seen = []
    finish_reason = 'stop'

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        Fake.seen.append(body)
        text = Fake.replies.pop(0) if Fake.replies else '{"add":[],"set":[],"remove":[]}'
        out = json.dumps({'choices': [{'message': {'content': text}, 'finish_reason': Fake.finish_reason}], 'usage': {'completion_tokens': 100}}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


class T(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(run.parse_ops('sure! ```json\n{"add":[{"table":"x","row":{"a":"}"}}]}\n```'),
                         {'add': [{'table': 'x', 'row': {'a': '}'}}], 'set': [], 'remove': []})
        self.assertIsNone(run.parse_ops('no json here'))
        self.assertIsNone(run.parse_ops('{"title": "not ops"}'))
        self.assertEqual(run.parse_ops('<think>{"add":[1]}</think>{"set":[]}')['add'], [])

    def test_checks(self):
        b = {'panels': [{'panel': 'rows'}], 'params': [{'owner': 'song', 'param': 'bpm', 'value': '120'}]}
        a = {'panels': [{'panel': 'rows'}, {'panel': 'mixer'}], 'params': [{'owner': 'song', 'param': 'bpm', 'value': '126'}]}
        c = lambda **k: dict({'table': 'panels', 'where': '', 'op': '>=', 'value': '1'}, **k)
        self.assertTrue(run.check(c(where='panel=mixer'), b, a))
        self.assertFalse(run.check(c(where='panel=mixer'), a, b))
        self.assertTrue(run.check(c(where='panel=mixer', op='=', value='0'), a, b))
        self.assertTrue(run.check(c(op='delta>=', value='1'), b, a))
        self.assertFalse(run.check(c(op='delta>=', value='2'), b, a))
        self.assertTrue(run.check(c(table='params', where='owner=song&param=bpm', op='up', value=''), b, a))
        self.assertFalse(run.check(c(table='params', where='owner=song&param=bpm', op='up', value=''), a, b))
        self.assertTrue(run.check(c(table='params|panels', op='changed>=', value='3'), b, a))
        self.assertTrue(run.check(c(table='params', where='param=bpm', op='value>=', value='126'), b, a))

    def test_every_check_is_used(self):
        script = run.rows(os.path.join(HERE, 'script.csv'))
        checks = run.rows(os.path.join(HERE, 'checks.csv'))
        steps = {s['step'] for s in script}
        self.assertEqual(len(script), 17)
        for c in checks:
            self.assertIn(c['step'], steps)
            self.assertTrue(c['correction'] or any(s['when'] == c['id'] for s in script), c['id'])
        for s in script:
            self.assertTrue(any(c['step'] == s['step'] and c['id'] != s['when'] for c in checks), 'ask %s has no check' % s['step'])

    def test_prune(self):
        ops = {'add': [{'table': 'clips', 'row': {'clip': 'a'}}, {'table': 'tracks', 'row': {}}, {'table': 'clips', 'row': {'clip': 'b'}}],
               'set': [{'table': 'strips', 'where': {'strip': 'x'}, 'to': {}}], 'remove': []}
        out = run.prune(ops, ['clips row 2: a clip sits on a track that exists; no strips row matches {"strip":"x"}'])
        self.assertEqual([a['row'].get('clip') for a in out['add']], ['a', None])
        self.assertEqual(out['set'], [])
        self.assertIsNone(run.prune(ops, ['something else']))

    def test_recipe_leaves_out_the_talk_run(self):
        pool = run.recipe_pool()
        self.assertTrue(pool)
        self.assertFalse(any(r['from'].startswith('talk') for r in pool))
        rec, score = run.nearest(pool, 'Can you pull one of those moving bubble things in here?')
        self.assertGreater(score, 0)

    def test_slim_is_smaller(self):
        st = os.path.join(run.RECEIPT, 'talk', 'state')
        full, slim = run.state_block(st, 'full'), run.state_block(st, 'slim')
        self.assertLess(len(slim), len(full) / 2)
        self.assertNotIn('\nrules\n', slim)
        self.assertIn('loop ', slim)

    def test_loop_with_a_fake_model(self):
        """Prose, then a refusal, then an accepted answer; a missed check brings one correction."""
        one = json.load(open(os.path.join(TALK, '01.json')))['ops']
        bad = {'add': [{'table': 'clips', 'row': {'clip': 'c1', 'track': 'nope', 'pattern': 'nope', 'bar': '1', 'bars': '1', 'mute': '0'}}], 'set': [], 'remove': []}
        Fake.replies = ['Here is a studio for you!', json.dumps(bad), json.dumps(one), json.dumps(bad), json.dumps(bad), json.dumps(bad)]
        Fake.seen = []
        srv = ThreadingHTTPServer(('127.0.0.1', 0), Fake)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        out = tempfile.mkdtemp(dir=HERE, prefix='test-runs-')
        try:
            args = run.argparse.Namespace(api='openai', base='http://127.0.0.1:%d/v1' % srv.server_port, key='', max_tokens=100,
                                          reasoning_effort='', think=None, num_ctx=0, timeout=30, tries=3, corrections=True, shots=False)
            script = [r for r in run.rows(os.path.join(HERE, 'script.csv')) if r['step'] == '1']
            checks = run.rows(os.path.join(HERE, 'checks.csv')) + [{'step': '1', 'id': 'never', 'table': 'panels', 'where': 'panel=balls', 'op': '>=', 'value': '1', 'correction': 'No, I mean with bubbles.'}]
            level = {'level': 'slim', 'state': 'slim', 'recipe': '0'}
            s = run.run_one('fake', level, args, script, checks, run.recipe_pool(), 'HARNESS', out)
            self.assertEqual((s['asked'], s['accepted'], s['not_json'], s['corrections'], s['corrections_that_fixed_it']), (1, 1, 1, 1, 0))
            self.assertEqual(s['refusals'], 4)  # one on the ask, three on the correction
            self.assertIn('refused', Fake.seen[2]['messages'][-1]['content'])
            self.assertIn('No, I mean with bubbles.', Fake.seen[3]['messages'][-1]['content'])
            self.assertTrue(os.path.exists(os.path.join(out, 'fake__slim', 'steps', '01.json')))
            self.assertFalse(os.path.exists(os.path.join(out, 'fake__slim', 'steps', '02.json')))
            self.assertTrue(any('refused-step1-correction' in f for f in os.listdir(os.path.join(out, 'fake__slim', 'steps'))))
        finally:
            srv.shutdown()
            srv.server_close()
            shutil.rmtree(out)


class Audit3(unittest.TestCase):
    """audit3 CX-15, AG-P2-1 (2026-12-26): the receipt names the cap; a --think it can't read is refused, not read as
    off; JSON format and thinking are not sent together; a reply cut off at the cap is counted as cut, not as not-JSON;
    a value that isn't a number never meets a number check."""

    def args(self, **k):
        a = dict(api='ollama', base='http://127.0.0.1:9', key='', max_tokens=100, reasoning_effort='', think=False, num_ctx=4096,
                 timeout=30, tries=1, corrections=False, shots=False, hardware='', levels='slim')
        a.update(k)
        return run.argparse.Namespace(**a)

    def test_think_is_read_strictly(self):
        self.assertEqual([run.think_arg(v) for v in ('off', 'false', 'on', 'True', 'low')], [False, False, True, True, 'low'])
        with self.assertRaises(run.argparse.ArgumentTypeError):
            run.think_arg('maybe')
        with self.assertRaises(SystemExit):
            run.main(['--think', 'maybe'])

    def test_the_ollama_body_states_thinking_and_keeps_json_format_apart_from_it(self):
        off = run.request_body('m', [], self.args(think=False))
        self.assertIs(off['think'], False)
        self.assertEqual((off['format'], off['options']['num_predict']), ('json', 100))
        on = run.request_body('m', [], self.args(think=True))
        self.assertIs(on['think'], True)
        self.assertNotIn('format', on)

    def test_the_receipt_names_every_setting(self):
        r = run.receipt_of(self.args(think='low'), ['qwen3.5:4b'], ['slim'])
        for k in ('max_tokens', 'num_ctx', 'think', 'format', 'timeout', 'reasoning_effort'):
            self.assertIn(k, r)
        self.assertEqual((r['max_tokens'], r['think'], r['format']), (100, 'low', ''))

    def test_numbers_only_count_as_numbers(self):
        c = {'table': 'params', 'where': '', 'op': 'up', 'value': ''}
        self.assertFalse(run.check(c, {'params': [{'value': 'loud'}]}, {'params': [{'value': 'quiet'}]}))
        self.assertTrue(run.check(c, {'params': [{'value': 'loud'}, {'value': '0.2'}]}, {'params': [{'value': '0.5'}]}))
        c = {'table': 'params', 'where': '', 'op': 'value>=', 'value': '0'}
        self.assertFalse(run.check(c, {}, {'params': [{'value': 'loud'}]}))

    def test_a_cut_off_reply_is_counted_as_cut(self):
        Fake.replies, Fake.seen, Fake.finish_reason = ['{"add": [{"table": "clips", "row": {"clip": "c1"'], [], 'length'
        srv = ThreadingHTTPServer(('127.0.0.1', 0), Fake)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        out = tempfile.mkdtemp(dir=HERE, prefix='test-runs-')
        try:
            args = self.args(api='openai', base='http://127.0.0.1:%d/v1' % srv.server_port)
            script = [r for r in run.rows(os.path.join(HERE, 'script.csv')) if r['step'] == '1']
            s = run.run_one('fake', {'level': 'slim', 'state': 'slim', 'recipe': '0'}, args, script, run.rows(os.path.join(HERE, 'checks.csv')),
                            run.recipe_pool(), 'HARNESS', out)
            self.assertEqual((s['cut'], s['not_json']), (1, 0))
            self.assertEqual(Fake.seen[0]['max_tokens'], 100)
        finally:
            Fake.finish_reason = 'stop'
            srv.shutdown()
            srv.server_close()
            shutil.rmtree(out)

if __name__ == '__main__':
    unittest.main()
