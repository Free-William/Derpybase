"""Checks for Derpy Pocket: the seal, the postbox, the PC's bridge and the rows. Every deliberate break in
mutants.csv must make them fail.   python test_pocket.py [--no-mutants]
The browser run against a real Derpy Home is e2e.mjs (node modules/pocket/e2e.mjs [--php])."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHP_SQLITE = bool(shutil.which("php")) and subprocess.run(
    ["php", "-r", "exit(extension_loaded('pdo_sqlite') ? 0 : 1);"], capture_output=True).returncode == 0
sys.path.insert(0, str(HERE))
import pocket as P  # noqa: E402


class StubHome:
    """Stands in for Derpy Home: records each call, answers like the real one (shapes from installer/derpy.py)."""

    def __init__(self):
        self.calls = []

    def call(self, method, path, body=None, headers=None, raw=None):
        self.calls.append((method, path, body, headers, raw))
        if path == "/api/status":
            return {"version": "t", "user": "sam", "plans": [{"name": "garden", "rows": [], "source": "x", "review": "big"}],
                    "doctor": [["secret-ish", True]], "tools": ["a"], "agents": [{"app": "codex", "here": True, "exe": "C:/Users/sam/codex.exe", "install": "irm ..."}]}
        if path.startswith("/api/door"):
            return {"installed": True, "offer": {"stopped": bool(body and body.get("on")), "enabled": True}, "events": [{"path": "C:/x"}]}
        return {"ok": True, "path": path, "body": body}


class Rig:
    """One PC (state + bridge), one postbox, one phone, all in a temp folder."""

    def __init__(self, tmp):
        self.box = P.Postbox(Path(tmp) / "pb.sqlite")
        self.state = P.State(Path(tmp) / "state")
        self.home = StubHome()
        self.work = Path(tmp) / "work"
        self.courier = Local(self.box)
        echo = [sys.executable, "-c", "import sys; print('derpy', *sys.argv[1:])"]
        self.bridge = P.Bridge(self.state, self.courier, self.home, derpy_argv=echo, work=self.work)
        self.k = P.Keys(b"\x07" * 32)
        self.pk = P.pin_key(self.k, "2468")
        data = self.state.load()
        data["devices"]["ph-1"] = {"name": "Test phone", "secret": P.b64u(self.k.secret), "pin_key": P.b64u(self.pk), "seq": 0}
        self.state.save(data)
        self.after = 0
        self.seq = 1000

    def send(self, verb, args=None, pin=None, seq=None, at=None, env=None):
        self.seq += 1
        s = self.seq if seq is None else seq
        req = {"seq": s, "at": time.time() * 1000 if at is None else at, "verb": verb, "args": args or {}}
        if pin is not None:
            req["pin"] = P.pin_proof(P.pin_key(self.k, pin), s, verb)
        self.box.put(self.k.to_box, json.dumps(env or P.seal(self.k, "p2b", req)).encode())
        self.bridge.tick()
        got = self.box.get([self.k.to_phone], self.after)
        if not got:
            return None
        self.after = got[-1]["id"]
        return P.open_seal(self.k, "b2p", got[-1]["e"])


class Local:
    """A courier straight to an in-process postbox (same calls as the HTTP one)."""

    def __init__(self, box):
        self.box = box

    def put(self, mb, env):
        return self.box.put(mb, json.dumps(env).encode())

    def get(self, mbs, after=0, wait=0):
        return self.box.get(mbs, after, 0)

    def ack(self, mb, upto):
        self.box.ack(mb, upto)


class Seal(unittest.TestCase):
    def test_round_trip_and_vectors(self):
        v = P.vectors()
        k = P.Keys(P.unb64u(v["secret"]))
        self.assertEqual(P.open_seal(k, "p2b", v["envelope"]), v["plain"])
        self.assertEqual(P.seal(k, "p2b", v["plain"], nonce=bytes(range(16))), v["envelope"])
        self.assertEqual(v["to_box"], "e374d9312c4eda433b3dbe44418dfb6d")       # the phone's tests pin the same value

    def test_tamper_direction_and_padding(self):
        k = P.Keys(b"\x01" * 32)
        env = P.seal(k, "p2b", {"verb": "glance"})
        bad = dict(env, c=env["c"][:10] + ("A" if env["c"][10] != "A" else "B") + env["c"][11:])
        self.assertRaises(ValueError, P.open_seal, k, "p2b", bad)
        self.assertRaises(ValueError, P.open_seal, k, "b2p", env)               # no reflecting a request back
        self.assertRaises(ValueError, P.open_seal, P.Keys(b"\x02" * 32), "p2b", env)
        short = P.seal(k, "p2b", {"verb": "glance"})
        longer = P.seal(k, "p2b", {"verb": "approve", "args": {"name": "garden"}})
        self.assertEqual(len(short["c"]), len(longer["c"]))                     # the size doesn't tell the verb

    def test_each_phone_has_its_own_mailboxes(self):
        a, b = P.Keys(b"\x01" * 32), P.Keys(b"\x02" * 32)
        self.assertNotEqual(a.to_box, b.to_box)
        self.assertNotEqual(a.to_box, a.to_phone)


class Postbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.box = P.Postbox(Path(self.tmp) / "pb.sqlite")
        self.env = json.dumps(P.seal(P.Keys(b"\x01" * 32), "p2b", {"x": 1})).encode()

    def tearDown(self):
        self.box.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_refuses_what_isnt_an_envelope(self):
        self.assertRaises(ValueError, self.box.put, "nothex" * 6, self.env)
        self.assertRaises(ValueError, self.box.put, "a" * 32, b'{"file": "secret.csv"}')
        self.assertRaises(ValueError, self.box.put, "a" * 32, b'["v","n","c","t"]')
        self.assertRaises(ValueError, self.box.put, "a" * 32, b'{"v":2,"n":"AA","c":"AA","t":"AA"}')
        self.assertRaises(ValueError, self.box.put, "a" * 32, b'{"v":1,"n":"bad!","c":"AA","t":"AA"}')
        self.assertRaises(OverflowError, self.box.put, "a" * 32, b" " * (P.L["envelope_bytes"] + 1))
        nan_err = []
        t = threading.Thread(target=lambda: self._capture_err(nan_err, self.box.get, ["a" * 32], 0, float("nan")), daemon=True)
        t.start()
        t.join(1.0)
        self.assertFalse(t.is_alive(), "wait=nan hung Postbox.get")
        self.assertTrue(nan_err and isinstance(nan_err[0], ValueError), nan_err)
        self.assertRaises(ValueError, self.box.seen, ["%032x" % i for i in range(P.L["max_mailboxes"] + 1)])

    @staticmethod
    def _capture_err(bucket, fn, *a):
        try:
            fn(*a)
        except Exception as e:
            bucket.append(e)

    def test_keeps_forgets_and_caps(self):
        mb = "a" * 32
        i = self.box.put(mb, self.env)
        self.assertEqual([x["id"] for x in self.box.get([mb])], [i])
        self.box.ack(mb, i)
        self.assertEqual(self.box.get([mb]), [])
        for _ in range(P.L["mailbox_items"] + 5):
            self.box.put(mb, self.env)
        self.assertEqual(len(self.box.get([mb])), P.L["mailbox_items"])
        self.box.db.execute("update env set at = at - ?", (P.L["ttl_seconds"] + 1,))
        self.assertEqual(self.box.get([mb]), [])                                 # a day old: gone

    def test_seen_and_long_poll(self):
        mb = "b" * 32
        self.assertEqual(self.box.seen([mb]), {})
        threading.Timer(0.3, lambda: self.box.put(mb, self.env)).start()
        t = time.time()
        got = self.box.get([mb], 0, 3)
        self.assertTrue(got and time.time() - t < 2.5)
        self.assertLess(self.box.seen([mb])[mb], 5)

    def test_http_postbox(self):
        import socket
        srv = P.relay_server(self.box, "127.0.0.1", 0, per_minute=5)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            port = srv.server_address[1]
            c = P.Courier("http://127.0.0.1:%d" % port)
            c.opener = __import__("urllib.request").request.build_opener(
                __import__("urllib.request").request.ProxyHandler({}), P._NoRedirect())
            i = c.put("c" * 32, json.loads(self.env))
            self.assertEqual(c.get(["c" * 32])[0]["id"], i)
            # bad / negative Content-Length returns 400 cleanly instead of crashing or unbounded read
            for hdr in (b"abc", b"-1"):
                with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                    s.sendall(b"POST /m/" + b"c" * 32 + b" HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: " + hdr + b"\r\n\r\n")
                    self.assertIn(b"400 Bad Request", s.recv(1024))
            # wait=nan returns 400 immediately instead of hanging a worker thread
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                s.sendall(b"GET /m/" + b"c" * 32 + b"?wait=nan HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
                self.assertIn(b"400 Bad Request", s.recv(1024))
            # 6th request in the same minute hits the per-minute brake (429)
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                s.sendall(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
                self.assertIn(b"429", s.recv(1024))
        finally:
            srv.shutdown()
            srv.server_close()

    def test_courier_refuses_redirects_bad_schemes_and_huge_replies(self):
        import http.server
        import urllib.error
        self.assertRaises(ValueError, P.Courier, "file:///etc/passwd")
        self.assertRaises(ValueError, P.Courier, "ftp://example.com")
        hit = []

        class Hostile(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path.startswith("/m/"):
                    self.send_response(302)
                    self.send_header("Location", "http://127.0.0.1:%d/internal" % self.server.server_address[1])
                    self.end_headers()
                elif self.path.startswith("/seen/"):
                    blob = b'{"seen":"' + b"x" * (P.L["relay_response_bytes"] + 64) + b'"}'
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(blob)))
                    self.end_headers()
                    self.wfile.write(blob)
                else:
                    hit.append(self.path)
                    self.send_response(200)
                    self.end_headers()

        srv = http.server.HTTPServer(("127.0.0.1", 0), Hostile)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            c = P.Courier("http://127.0.0.1:%d" % srv.server_address[1])
            self.assertTrue(any(isinstance(h, P._NoRedirect) for h in c.opener.handlers))
            c.opener = __import__("urllib.request").request.build_opener(
                __import__("urllib.request").request.ProxyHandler({}),
                *[h for h in c.opener.handlers if isinstance(h, P._NoRedirect)])
            self.assertRaises(urllib.error.HTTPError, c.get, ["a" * 32])
            self.assertEqual(hit, [])
            self.assertRaises(ValueError, c._req, "GET", "/seen/" + "a" * 32)
        finally:
            srv.shutdown()
            srv.server_close()


    @unittest.skipUnless(PHP_SQLITE, "no php with SQLite here (the Windows runner's php has pdo_sqlite off)")
    def test_php_postbox_under_many_at_once(self):
        """Hosting runs many requests at once. Each one writes (the flood brake, seen stamps), so a read left
        open used to turn a neighbour's write into a 500 "database is locked" (PHP end-to-end, 2026-12-21)."""
        import socket
        import urllib.request
        for f in ("relay.php",):
            shutil.copy(HERE / "relay" / f, self.tmp)
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        php = subprocess.Popen(["php", "-S", "127.0.0.1:%d" % port, "relay.php"], cwd=self.tmp,
                               env={**__import__("os").environ, "PHP_CLI_SERVER_WORKERS": "8"},
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            base, mb = "http://127.0.0.1:%d" % port, "d" * 32
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for _ in range(50):
                try:
                    op.open(base + "/", timeout=2).read(); break
                except OSError:
                    time.sleep(0.1)
            codes = []

            def hit(url, body=None):
                try:
                    codes.append(op.open(urllib.request.Request(url, data=body), timeout=20).status)
                except urllib.error.HTTPError as e:
                    codes.append(e.code)
            jobs = []
            for _ in range(60):
                jobs += [threading.Thread(target=hit, args=(base + "/m/" + mb, self.env)),
                         threading.Thread(target=hit, args=(base + "/seen/" + mb,)),
                         threading.Thread(target=hit, args=(base + "/m/" + mb + "?after=0&wait=0",))]
            for j in jobs:
                j.start()
            for j in jobs:
                j.join()
            self.assertEqual(sorted(set(codes)), [200], "every request answered, none locked out")
            self.assertEqual(len(codes), 180)
        finally:
            php.kill(); php.wait()


class Bridge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.r = Rig(self.tmp)

    def tearDown(self):
        self.r.box.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_glance_sends_only_the_picked_fields(self):
        rep = self.r.send("glance")
        self.assertTrue(rep["ok"])
        self.assertNotIn("doctor", rep["data"])
        self.assertNotIn("tools", rep["data"])
        self.assertEqual(rep["data"]["agents"], [{"app": "codex", "here": True}])   # no paths, no install lines
        self.assertNotIn("review", rep["data"]["plans"][0])

    def test_replay_old_and_tampered_envelopes(self):
        self.assertTrue(self.r.send("glance", seq=5000)["ok"])
        self.assertIn("replay", self.r.send("glance", seq=5000)["error"])
        self.assertIn("replay", self.r.send("glance", seq=4000)["error"])
        self.assertIn("too old", self.r.send("glance", seq=6000, at=time.time() * 1000 - 3600e3)["error"])
        env = P.seal(self.r.k, "p2b", {"seq": 7000, "at": time.time() * 1000, "verb": "stop"})
        env["c"] = env["c"][:10] + ("A" if env["c"][10] != "A" else "B") + env["c"][11:]   # not the last char: its low bits are padding
        self.assertIsNone(self.r.send("x", env=env))                             # not ours: no answer at all
        self.assertEqual(self.r.home.calls, [("GET", "/api/status", None, None, None)])

    def test_a_bit_flipped_request_is_refused(self):
        # The keystream is XORed in, so without the tag a meddler who guesses the plaintext could turn
        # "door" (look) into "stop" (brake) by flipping bits. The tag must refuse it.
        req = {"seq": 9000, "at": time.time() * 1000, "verb": "door", "args": {}}
        env = P.seal(self.r.k, "p2b", req)
        plain = P.pad(json.dumps(req, separators=(",", ":")).encode())
        at = plain.index(b'"door"') + 1
        c = bytearray(P.unb64u(env["c"]))
        for i, (a, b) in enumerate(zip(b"door", b"stop")):
            c[at + i] ^= a ^ b
        env["c"] = P.b64u(bytes(c))
        self.assertIsNone(self.r.send("x", env=env))
        self.assertEqual(self.r.home.calls, [])

    def test_tiers_from_rows(self):
        self.assertIn("command", self.r.send("run")["error"])
        self.assertIn("doesn't know", self.r.send("format-disk")["error"])
        self.assertIn("PIN", self.r.send("approve", {"name": "garden", "approvals": [{"target": "garden.a"}]})["error"])
        rep = self.r.send("approve", {"name": "garden", "approvals": [{"target": "garden.a"}], "load": True, "extra": "x"}, pin="2468")
        self.assertTrue(rep["ok"], rep)
        self.assertEqual(self.r.home.calls[-1][:3], ("POST", "/api/approve", {"name": "garden", "approvals": [{"target": "garden.a"}], "load": True}))

    def test_wrong_pins_lock_to_look_only_but_stop_still_works(self):
        for i in range(P.L["pin_tries"]):
            rep = self.r.send("approve", {"name": "garden", "approvals": []}, pin="0000")
            self.assertFalse(rep["ok"])
        self.assertTrue(rep["locked"])
        self.assertIn("locked", self.r.send("approve", {"name": "g", "approvals": []}, pin="2468")["error"])
        self.assertIn("locked", self.r.send("note", {"text": "hi"})["error"])
        self.assertTrue(self.r.send("glance")["ok"])
        stop = self.r.send("stop")
        self.assertTrue(stop["ok"])
        self.assertEqual(self.r.home.calls[-1][:3], ("POST", "/api/door/stop", {"on": True}))
        self.assertNotIn("events", stop["data"])                                 # door paths stay on the PC

    def test_right_pin_resets_misses(self):
        self.r.send("wake", {"app": "codex", "on": "on"}, pin="0000")
        self.assertEqual(self.r.send("wake", {"app": "codex", "on": "on"}, pin="2468")["pin_tries_left"], P.L["pin_tries"])

    def test_derpy_verbs_fill_argv_slots_never_a_shell(self):
        rep = self.r.send("wake", {"app": "codex", "on": "yes please"}, pin="2468")
        self.assertEqual(rep["data"]["lines"], ["derpy agents --wake off codex"])
        self.assertIn("agent app", self.r.send("wake", {"app": "codex; rm -rf ~", "on": "on"}, pin="2468")["error"])
        rep = self.r.send("say", {"text": "hello $(whoami) & bye"})
        self.assertEqual(rep["data"]["lines"], ["derpy say --from pocket -- hello $(whoami) & bye"])
        # Flag injection attempts stay after "--" so "--from pocket" can never be stripped or spoofed.
        rep = self.r.send("say", {"text": "--", "to": "box-beast"})
        self.assertEqual(rep["data"]["lines"], ["derpy say --from pocket --to box-beast -- --"])
        rep = self.r.send("say", {"text": "--file"})
        self.assertEqual(rep["data"]["lines"], ["derpy say --from pocket -- --file"])
        self.assertIn("recipient", self.r.send("say", {"text": "hi", "to": "--file /etc/passwd"})["error"])

    def test_note_and_file(self):
        rep = self.r.send("note", {"text": "water plot B"})
        self.assertTrue((self.r.work / rep["data"]["saved"]).read_text().endswith("water plot B\n"))
        big = P.b64u(b"x" * (P.L["file_bytes"] + 1))
        self.assertIn("KB", self.r.send("send-file", {"name": "a.csv", "data": big})["error"])
        self.assertIn("corrupted", self.r.send("send-file", {"name": "a.csv", "data": "not!b64!"})["error"])
        self.assertTrue(self.r.send("send-file", {"name": "../../a b.csv", "data": P.b64u(b"a,b\n1,2\n")})["ok"])
        self.assertEqual(self.r.home.calls[-1][3]["X-Filename"], "a%20b.csv")
        self.assertIn("bad plan", self.r.send("plan", {"name": ".."})["error"])
        self.assertIn("bad job", self.r.send("job", {"id": "../x", "since": 0})["error"])
        self.assertIn("bad job", self.r.send("job", {"id": "j1", "since": "abc"})["error"])

    def test_poison_pill_and_nan_clock_bypass_refused(self):
        # Non-standard JSON NaN/Infinity is refused directly by open_seal (strict JSON) and handle.
        self.assertRaises(ValueError, P.open_seal, self.r.k, "p2b", P.seal(self.r.k, "p2b", {"seq": 1, "at": float("nan"), "verb": "glance"}))
        for payload in (
            [1, 2, 3],
            {"seq": 1001, "at": float("nan"), "verb": "glance"},
            {"seq": 1002, "at": float("inf"), "verb": "glance"},
            {"seq": "bad", "at": time.time() * 1000, "verb": "glance"},
            {"seq": 1003, "at": "bad", "verb": "glance"},
            {"seq": 1004, "at": time.time() * 1000, "verb": "note", "args": ["text"]},
        ):
            env = P.seal(self.r.k, "p2b", payload)
            rep = self.r.send("x", env=env)
            self.assertTrue(rep is None or not rep["ok"], (payload, rep))
        # Malleated base64url tag is refused by both Postbox and open_seal/handle (even from a hostile relay).
        good = P.seal(self.r.k, "p2b", {"seq": 1005, "at": time.time() * 1000, "verb": "glance"})
        bad_env = dict(good, t=good["t"] + "!!!")
        self.assertRaises(ValueError, P.open_seal, self.r.k, "p2b", bad_env)
        self.assertIsNone(self.r.bridge.handle(self.r.state.load(), "ph-1", bad_env))
        # Bridge is still alive and serves the next valid request cleanly.
        self.assertTrue(self.r.send("glance", seq=2000)["ok"])

    def test_revoked_phone_is_not_heard(self):
        data = self.r.state.load()
        data["devices"]["ph-1"]["revoked"] = True
        self.r.state.save(data)
        self.assertIsNone(self.r.send("glance"))

    def test_lock_me_and_events_log(self):
        self.assertTrue(self.r.send("lock-me")["data"]["locked"])
        self.r.send("note", {"text": "private words"})
        log = (self.r.state.d / "events.csv").read_text()
        self.assertIn("lock-me,brake,done", log)
        self.assertIn("note,do,refused", log)
        self.assertNotIn("private words", log)

    def test_replies_fit_one_envelope(self):
        big = {"lines": ["x" * 300] * 1000, "text": "y" * 200000}
        trimmed_big = P.trim(big, P.L["reply_bytes"])
        self.assertLessEqual(len(json.dumps(trimmed_big, ensure_ascii=False).encode()), P.L["reply_bytes"])
        self.assertIn("text", trimmed_big)
        self.assertTrue(trimmed_big["text"].endswith("…"))
        wide = {"re": 1, "verb": "glance", "ok": True, "data": {f"k{i}": "x" * 20 for i in range(3000)}}
        trimmed = P.trim(wide, P.L["reply_bytes"])
        self.assertLessEqual(len(json.dumps(trimmed, ensure_ascii=False).encode()), P.L["reply_bytes"])
        self.assertEqual(trimmed["re"], 1)


class Pairing(unittest.TestCase):
    def test_pair_needs_the_pcs_yes(self):
        tmp = tempfile.mkdtemp()
        try:
            for answer, want in (("n", None), ("y", "ph-")):
                box = P.Postbox(Path(tmp) / ("pb-%s.sqlite" % answer))
                st = P.State(Path(tmp) / ("st-%s" % answer))
                c = Local(box)
                asked = []

                def out(s):
                    if s.startswith("PAIR-LINK"):
                        info = json.loads(P.unb64u(s.split("#pair=")[1]))
                        k = P.Keys(P.unb64u(info["s"]))
                        hello = P.seal(k, "p2b", {"seq": 1, "at": time.time() * 1000, "verb": "hello", "args": {"name": "Pixel", "pin_key": P.b64u(b"k" * 32)}})
                        asked.append(P.confirm_code(k, hello))
                        c.put(k.to_box, hello)
                dev = P.pair(st, c, "http://pb", "https://app", "PC", confirm=lambda q: (asked.append(q), answer)[1], wait_s=2, out=out, page=False)
                self.assertIn(asked[0][:3] + " " + asked[0][3:], asked[1])       # the PC shows the phone's code
                if want:
                    self.assertTrue(dev.startswith(want))
                    saved = st.load()
                    self.assertEqual(saved["devices"][dev]["name"], "Pixel")
                    self.assertEqual(saved["relay"], "http://pb")
                    self.assertEqual(saved["app"], "https://app")
                else:
                    self.assertIsNone(dev)
                    self.assertEqual(st.load()["devices"], {})
                box.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_pair_cleans_up_page_on_interrupt_and_bad_pinkey(self):
        tmp = tempfile.mkdtemp()
        try:
            box = P.Postbox(Path(tmp) / "pb.sqlite")
            st = P.State(Path(tmp) / "st")
            c = Local(box)

            def out_bad(s):
                if s.startswith("PAIR-LINK"):
                    info = json.loads(P.unb64u(s.split("#pair=")[1]))
                    k = P.Keys(P.unb64u(info["s"]))
                    hello = P.seal(k, "p2b", {"seq": 1, "at": time.time() * 1000, "verb": "hello", "args": {"name": "Phone", "pin_key": "!!!"}})
                    c.put(k.to_box, hello)

            def abort(_q):
                raise RuntimeError("cancelled")

            self.assertRaises(RuntimeError, P.pair, st, c, "http://pb", "https://app", "PC", confirm=abort, wait_s=2, out=out_bad, page=True)
            self.assertFalse((st.d / "pair.html").exists(), "pair.html must be deleted even if pairing aborts")
            dev = P.pair(st, c, "http://pb", "https://app", "PC", confirm=lambda q: "y", wait_s=2, out=out_bad, page=True)
            self.assertTrue(dev and st.load()["devices"][dev]["pin_key"] == "")
            self.assertFalse((st.d / "pair.html").exists())
            box.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_cli_remembers_saved_relay(self):
        tmp = tempfile.mkdtemp()
        try:
            box = P.Postbox(Path(tmp) / "pb.sqlite")
            srv = P.relay_server(box, "127.0.0.1", 0)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                relay = "http://127.0.0.1:%d" % srv.server_address[1]
                st = P.State(Path(tmp) / "st")
                data = st.load()
                data["relay"] = relay
                data["app"] = "https://app"
                st.save(data)
                # No --relay needed once saved in state.
                rc = P.main(["run", "--state", str(st.d), "--home", "http://127.0.0.1:9", "--token", "t", "--once"])
                self.assertEqual(rc, 0)
            finally:
                srv.shutdown()
                srv.server_close()
                box.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class Rows(unittest.TestCase):
    def test_every_verb_has_a_tier_and_a_way(self):
        tiers = {r["tier"] for r in P.rows("tiers.csv")}
        screens = {r["screen"] for r in P.rows("screens.csv")}
        for v in P.rows("verbs.csv"):
            self.assertIn(v["tier"], tiers, v["verb"])
            if v["tier"] != "never":
                self.assertIn(v["kind"], ("home", "derpy", "pocket"), v["verb"])
                self.assertIn(v["screen"], screens, v["verb"])
            else:
                self.assertEqual(v["kind"], "", "a never-verb must have no way to run: " + v["verb"])
            self.assertTrue(v["meaning"])

    def test_phone_app_rows_are_fresh(self):
        got = (HERE / "app" / "rows.js").read_text("utf-8")
        want = "window.POCKET_ROWS = %s;\n" % json.dumps(P.baked(), indent=1, ensure_ascii=False)
        self.assertTrue(got.endswith(want), "app/rows.js is stale: run python pocket.py bake")

    def test_client_and_php_hardening_guards(self):
        app_js = (HERE / "app" / "app.js").read_text("utf-8")
        self.assertNotIn("el.innerHTML", app_js)
        self.assertIn("delete self.pending[seq];", app_js)
        self.assertIn("function okRelay(", app_js)
        self.assertIn("function parsePairText(", app_js)
        self.assertIn("this.deadline && Date.now() >= this.deadline", app_js)
        self.assertIn("function stopPair()", app_js)
        self.assertIn("if (pairLink) { pairLink.close(); pairLink = null; }", app_js)
        self.assertIn("link.deadline = deadline;", app_js)
        self.assertIn("if(!api){onCopyFail(", P.PAIR_PAGE)
        sw_js = (HERE / "app" / "sw.js").read_text("utf-8")
        self.assertIn("if (r.ok)", sw_js)
        php = (HERE / "relay" / "relay.php").read_text("utf-8")
        self.assertIn("is_finite($wait)", php)
        self.assertIn("delete from seen where at < ?", php)
        self.assertGreaterEqual(php.count("$st->closeCursor();"), 2)

    @unittest.skipUnless(shutil.which("node"), "node is required to execute client pairing scripts")
    def test_pair_page_clipboard_fallback_and_a11y(self):
        html = P.PAIR_PAGE.replace("__LINK__", json.dumps("https://app.example/#pair=SYNTH")).replace("__QR__", "function drawQR(){}")
        self.assertIn("role=status aria-live=polite", html)
        self.assertIn("shares this clipboard", html)
        script = html.split("<script>", 1)[1].rsplit("</script>", 1)[0]
        harness = r"""
const vm = require('node:vm'), assert = require('node:assert/strict');
const script = process.env.PAIR_SCRIPT;
const unhandled = [];
process.on('unhandledRejection', (e) => unhandled.push(e));
function makeEl(id, extra) {
  return Object.assign({
    id, textContent: '', className: '', value: '', hidden: id === 'linkwrap', attrs: {},
    focused: false, selected: false,
    setAttribute(k, v) { this.attrs[k] = String(v); },
    focus() { this.focused = true; },
    select() { this.selected = true; }
  }, extra || {});
}
async function runCase(clip) {
  const els = {
    q: makeEl('q'), cp: makeEl('cp', { textContent: 'Copy pairing link' }),
    show: makeEl('show', { textContent: 'Show link to select' }),
    cpmsg: makeEl('cpmsg'), linkwrap: makeEl('linkwrap'), linkbox: makeEl('linkbox')
  };
  const ctx = {
    document: { getElementById: (id) => els[id] },
    navigator: clip === 'absent' ? {} : { clipboard: clip },
    Promise
  };
  vm.createContext(ctx);
  vm.runInContext(script, ctx);
  return els;
}
(async () => {
  // 1. Success path
  let wrote = null;
  let els = await runCase({ writeText: (t) => { wrote = t; return Promise.resolve(); } });
  els.cp.onclick();
  await new Promise((r) => setImmediate(r));
  assert.equal(wrote, 'https://app.example/#pair=SYNTH');
  assert.equal(els.cp.textContent, 'Copied — paste in Derpy Pocket');
  assert.match(els.cpmsg.textContent, /copied/i);
  assert.equal(els.linkwrap.hidden, true);

  // 2. Denied / rejected clipboard promise -> visible + aria-live feedback, revealed & selected link, zero unhandled rejections
  els = await runCase({ writeText: () => Promise.reject(new Error('NotAllowedError')) });
  els.cp.onclick();
  await new Promise((r) => setImmediate(r));
  assert.notEqual(els.cp.textContent, 'Copy pairing link');
  assert.equal(els.cpmsg.className, 'err');
  assert.match(els.cpmsg.textContent, /denied/i);
  assert.equal(els.linkwrap.hidden, false);
  assert.equal(els.linkbox.value, 'https://app.example/#pair=SYNTH');
  assert.equal(els.linkbox.focused, true);
  assert.equal(els.linkbox.selected, true);

  // 3. Absent navigator.clipboard -> visible + aria-live feedback, revealed & selected link
  els = await runCase('absent');
  els.cp.onclick();
  assert.notEqual(els.cp.textContent, 'Copy pairing link');
  assert.equal(els.cpmsg.className, 'err');
  assert.match(els.cpmsg.textContent, /unavailable/i);
  assert.equal(els.linkwrap.hidden, false);
  assert.equal(els.linkbox.value, 'https://app.example/#pair=SYNTH');
  assert.equal(els.linkbox.selected, true);

  // 4. On-demand show / hide toggle
  els = await runCase('absent');
  els.show.onclick();
  assert.equal(els.linkwrap.hidden, false);
  assert.equal(els.linkbox.value, 'https://app.example/#pair=SYNTH');
  assert.equal(els.show.attrs['aria-expanded'], 'true');
  els.show.onclick();
  assert.equal(els.linkwrap.hidden, true);
  assert.equal(els.linkbox.value, '');
  assert.equal(els.show.attrs['aria-expanded'], 'false');

  await new Promise((r) => setImmediate(r));
  assert.equal(unhandled.length, 0, 'unhandled rejections: ' + unhandled);
})().catch((e) => { console.error(e); process.exit(1); });
"""
        r = subprocess.run(["node", "-e", harness], env={**__import__("os").environ, "PAIR_SCRIPT": script},
                           capture_output=True, text=True, timeout=15)
        self.assertEqual(r.returncode, 0, r.stderr or r.stdout)

    @unittest.skipUnless(shutil.which("node"), "node is required to execute app.js pairing lifecycle tests")
    def test_app_pairing_lifecycle_and_cancellation(self):
        harness = r"""
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const rowsSrc = fs.readFileSync(process.env.ROWS_JS, 'utf8');
const appSrc = fs.readFileSync(process.env.APP_JS, 'utf8').split('  (async function start()')[0]
  + 'Object.assign(window, {pairWith, Relay, Link, state, setFlight: fn => { flight = fn; }, setUseBox: fn => { useBox = fn; }});})();';
const turn = () => new Promise((r) => setImmediate(r));

function makeEnv(opts) {
  opts = opts || {};
  const ids = {}, buttons = {}, reads = [];
  let scrim = null, now = 1000000, resume = null, puts = 0, usedBox = null;
  function element(tag) {
    return {
      tag, children: [], textContent: '', value: '', hidden: false, className: '',
      appendChild(c) { this.children.push(c); },
      remove() { this.removed = true; },
      addEventListener(k, fn) { this[k] = fn; },
      setAttribute(k, v) {
        this[k] = v;
        if (k === 'id') ids['#' + v] = this;
        if (k === 'aria-label') buttons[v] = this;
        if (v === 'scrim') scrim = this;
      }
    };
  }
  const sealStub = Object.assign({
    unb64u: () => new Uint8Array(32),
    keysFrom: async () => ({ toBox: 'tb', toPhone: 'tp' }),
    pinKeyBytes: async () => new Uint8Array(32),
    b64u: () => 'AA',
    seal: async (_k, _dir, obj) => obj,
    open: async (_k, _dir, obj) => obj,
    confirmCode: async () => '123456'
  }, opts.seal || {});
  const ctx = {
    window: { PocketSeal: sealStub },
    document: { querySelector: (k) => (ids[k] = ids[k] || element('el')), createElement: element, createTextNode: (t) => ({ textContent: t }), body: element('body') },
    localStorage: { getItem: () => '{"mute":true,"calm":true}', setItem() {} },
    location: { hash: '', pathname: '/', search: '' },
    history: { replaceState() {} },
    Date: { now: () => now },
    URL,
    indexedDB: {
      open: () => {
        const r = {
          result: {
            transaction: () => {
              const t = { objectStore: () => ({ put() {}, getAll() { return { result: [] }; }, delete() {} }) };
              setImmediate(() => t.oncomplete && t.oncomplete());
              return t;
            }
          }
        };
        setImmediate(() => r.onsuccess && r.onsuccess());
        return r;
      }
    },
    setTimeout, clearTimeout
  };
  vm.createContext(ctx);
  vm.runInContext(rowsSrc, ctx);
  vm.runInContext(appSrc, ctx);
  const { pairWith, Relay, Link, state, setFlight, setUseBox } = ctx.window;
  setFlight(() => {});
  setUseBox((b) => { usedBox = b; });
  Relay.prototype.put = async () => { puts++; return puts; };
  Relay.prototype.ack = async () => {};
  Relay.prototype.get = () => new Promise((resolve) => { reads.push(now); resume = resolve; });
  return {
    ids, buttons, reads, pairWith, state,
    get scrim() { return scrim; },
    get puts() { return puts; },
    get usedBox() { return usedBox; },
    get now() { return now; },
    set now(v) { now = v; },
    resume: (items) => { const fn = resume; resume = null; if (fn) fn(items); },
    enterPin: async () => {
      for (let i = 0; i < 2; i++) {
        for (const d of '1234') buttons[d].click();
        buttons.Done.click();
        await turn();
      }
    }
  };
}

(async () => {
  // 1. Dismiss before expiry stops polling after in-flight read
  let e = makeEnv();
  await e.pairWith({ v: 1, s: 'syn', relay: 'https://example.invalid', exp: e.now / 1000 + 600 });
  await e.enterPin();
  assert.equal(e.puts, 1);
  assert.equal(e.reads.length, 1);
  e.scrim.click();
  assert.equal(e.ids['#sheet'].hidden, true);
  e.now += 601000;
  for (let i = 0; i < 3; i++) { e.resume([]); await turn(); e.now += 20000; }
  assert.equal(e.reads.length, 1, 'dismissed sheet kept polling');

  // 2. Expiry while sheet remains open stops polling and shows retry message
  e = makeEnv();
  await e.pairWith({ v: 1, s: 'syn', relay: 'https://example.invalid', exp: e.now / 1000 + 600 });
  await e.enterPin();
  assert.equal(e.puts, 1);
  assert.equal(e.reads.length, 1);
  e.now += 601000;
  for (let i = 0; i < 3; i++) { e.resume([]); await turn(); e.now += 20000; }
  assert.equal(e.reads.length, 1, 'expired open sheet kept polling');
  assert.match(e.ids['#pairwait'].textContent, /expired/i);

  // 3. Real timer expiry while sheet stays open stops link & updates #pairwait
  e = makeEnv();
  await e.pairWith({ v: 1, s: 'syn', relay: 'https://example.invalid', exp: e.now / 1000 + 0.04 });
  await e.enterPin();
  assert.equal(e.reads.length, 1);
  await new Promise((r) => setTimeout(r, 80));
  assert.match(e.ids['#pairwait'].textContent, /expired/i);
  e.resume([]);
  await turn();
  assert.equal(e.reads.length, 1, 'timer-expired sheet polled again');

  // 4. Dismissal during async PIN derivation prevents posting hello or polling
  let releasePin = null;
  e = makeEnv({ seal: { pinKeyBytes: () => new Promise((r) => { releasePin = () => r(new Uint8Array(32)); }) } });
  await e.pairWith({ v: 1, s: 'syn', relay: 'https://example.invalid', exp: e.now / 1000 + 600 });
  await e.enterPin();
  e.scrim.click();
  releasePin();
  await turn(); await turn();
  assert.equal(e.puts, 0, 'cancelled pairing still posted hello');
  assert.equal(e.reads.length, 0, 'cancelled pairing still polled');

  // 5. Control: valid hello reply completes pairing and switches to paired box
  e = makeEnv();
  let lastHelloSeq = null;
  const origPut = e.pairWith; // keep reference
  await e.pairWith({ v: 1, s: 'syn', relay: 'https://example.invalid', exp: e.now / 1000 + 600 });
  const boxNow = e.now;
  await e.enterPin();
  assert.equal(e.puts, 1);
  assert.equal(e.reads.length, 1);
  e.resume([{ id: 1, e: { re: boxNow, verb: 'hello', ok: true, data: { device: 'ph-99' } } }]);
  await turn(); await turn();
  assert.equal(e.ids['#sheet'].hidden, true);
  assert.ok(e.usedBox && e.usedBox.paired && e.usedBox.device === 'ph-99', 'valid pairing did not complete');
})().catch((err) => { console.error(err); process.exit(1); });
"""
        r = subprocess.run(
            ["node", "-e", harness],
            env={**__import__("os").environ, "ROWS_JS": str(HERE / "app" / "rows.js"), "APP_JS": str(HERE / "app" / "app.js")},
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(r.returncode, 0, r.stderr or r.stdout)


def mutants():
    caught = missed = 0
    for m in csv.DictReader(open(HERE / "mutants.csv", newline="", encoding="utf-8")):
        if m["file"].startswith("relay/") and not PHP_SQLITE:
            print("%s: skipped here (no php with SQLite) - %s" % (m["id"], m["what_breaks"]))
            continue
        tmp = Path(tempfile.mkdtemp(prefix="pocket-mut-"))
        try:
            for name in ("rows", "app", "relay"):
                shutil.copytree(HERE / name, tmp / name)
            for name in ("pocket.py", "test_pocket.py"):
                shutil.copy(HERE / name, tmp)
            src = (HERE / m["file"]).read_text(encoding="utf-8")
            if src.count(m["find"]) != 1:
                print("%s: find text found %d times" % (m["id"], src.count(m["find"])))
                missed += 1
                continue
            (tmp / m["file"]).write_text(src.replace(m["find"], m["replace"]), encoding="utf-8")
            r = subprocess.run([sys.executable, str(tmp / "test_pocket.py"), "--no-mutants"], capture_output=True, text=True, timeout=300)
            ok = r.returncode != 0
            caught += ok
            missed += not ok
            print("%s: %s - %s" % (m["id"], "caught" if ok else "MISSED", m["what_breaks"]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print("%d/%d deliberate breaks caught" % (caught, caught + missed))
    return missed == 0


if __name__ == "__main__":
    no_mut = "--no-mutants" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--no-mutants"]
    res = unittest.main(exit=False, verbosity=1).result
    if not res.wasSuccessful():
        sys.exit(1)
    if not no_mut and not mutants():
        sys.exit(1)
