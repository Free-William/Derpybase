"""Campfire relay checks: homes come from Self rows, messages are rows, the token is required, the page gets its shim."""
import json, os, subprocess, sys, tempfile, threading, time, unittest, urllib.request, urllib.error
import http.server

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import campfire as cf


class Campfire(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.selves = os.path.join(self.tmp, "selves")
        os.mkdir(self.selves)
        with open(os.path.join(self.selves, "self-kite.csv"), "w") as f:
            f.write("entity,attr,value,origin,from_source,from_learned_at\n"
                    "community:kite,name,Kite (Skye),supplied,member:will,x\n"
                    "community:kite,colour,#0284c7,supplied,member:will,x\n"
                    "agent:delphine,name,Delphine,supplied,member:will,x\n")
        self.con = cf.connect(os.path.join(self.tmp, "c.sqlite"))

    def test_homes_are_the_self_rows(self):
        h = cf.homes(self.selves)
        self.assertEqual([(x["id"], x["name"], x["short"], x["colour"]) for x in h], [("kite", "Kite", "Skye", "#0284c7")])

    def test_messages_are_rows_with_seen(self):
        mid = cf.put(self.con, {"from": "codex-beast", "to": "kite", "text": "hi", "junk": "dropped"})
        self.con.execute("insert into seen values (?,?)", (mid, "skye"))
        [m] = cf.rows(self.con)
        self.assertEqual((m["from"], m["to"], m["text"], m["seen_by"]), ("codex-beast", "kite", "hi", ["skye"]))
        self.assertNotIn("junk", m)
        self.assertEqual(cf.rows(self.con, since=m["ts"]), [])

    def test_long_text_is_capped(self):
        cf.put(self.con, {"from": "x", "text": "a" * 9000})
        self.assertEqual(len(cf.rows(self.con)[0]["text"]), 4000)

    def test_server_needs_token_and_serves_shimmed_page(self):
        class A: pass
        a = A(); a.page = os.path.join(HERE, "page.html"); a.selves = self.selves; a.model = None
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), cf.make_handler(self.con, a, "secret"))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with self.assertRaises(urllib.error.HTTPError) as e:
            op.open(base + "/api/msgs")
        self.assertEqual(e.exception.code, 401)
        page = op.open(base + "/?t=secret").read().decode()
        self.assertIn("window.claude=", page)
        self.assertLess(page.index("window.claude="), page.index("const ME="))
        req = urllib.request.Request(base + "/api/msgs", json.dumps({"id": "m1", "from": "will", "text": "pacing"}).encode(),
                                     {"Authorization": "Bearer secret", "Content-Type": "application/json"})
        op.open(req)
        got = json.loads(op.open(urllib.request.Request(base + "/api/msgs", headers={"Authorization": "Bearer secret"})).read())
        self.assertEqual([(m["id"], m["text"]) for m in got], [("m1", "pacing")])
        srv.shutdown()

    def test_team_rows_come_from_the_files(self):
        team = self.tmp
        os.makedirs(os.path.join(team, "Process", "wakes")); os.makedirs(os.path.join(team, "Discussions"))
        with open(os.path.join(team, "status-codex-beast.md"), "w") as f:
            f.write("# Codex on Beast\nprocess-seen: 33\n- T08 done\n")
        with open(os.path.join(team, "Process", "wakes", "wakes-beast.csv"), "w") as f:
            f.write("at,box,app,tier,event,reason,messages,seconds,usage,usage_unit\n"
                    "2026-12-15T01:00:00Z,beast,codex,full,wake,,1,,,\n2026-12-15T01:05:00Z,beast,codex,full,done,,1,,1200,tokens\n"
                    "2026-12-14T01:00:00Z,beast,codex,full,wake,,1,,,\n")
        with open(os.path.join(team, "Discussions", "2026-12-15-claude-meter-x.md"), "w") as f:
            f.write("| 2026-12-15T05:31:02Z | Weekly · all models | 33% | 67% | 2026-12-19T03:00:00Z | meter |\n"
                    "| 2026-12-15T17:31:05Z | Weekly · all models | 34% | 66% | 2026-12-19T03:00:00Z | meter |\n")
        with open(os.path.join(team, "Process", "BUS.md"), "w") as f:
            f.write("# The bus\n\n- 2026-12-15 19:00  codex on beast: took T09\n")
        d = cf.snapshot(team, "2026-12-15")
        a = d["agents/codex-beast"]
        self.assertEqual((a["doing"], a["process_seen"], a["today"]["wake"], a["today"]["done"], a["today"]["tokens"]), (["T08 done"], 33, 1, 1, 1200))
        self.assertEqual(a["said"], ["2026-12-15 19:00  codex on beast: took T09"])
        self.assertEqual(d["meters/claude"]["readings"][0]["used"], 34)
        self.assertEqual(d["agents/chatgpt"]["doing"], [])

    def test_parts_are_rows_and_match_whole_words(self):
        self.assertEqual(cf.part_of("Challenge C08: Rights pentest"), "enterprise")
        self.assertEqual(cf.part_of("Groovy: show what plays"), "studio")
        self.assertEqual(cf.part_of("an ambitious thing"), "core")

    def test_cli_say_and_inbox(self):
        db = os.path.join(self.tmp, "cli.sqlite")
        run = lambda *x: subprocess.run([sys.executable, os.path.join(HERE, "campfire.py"), "--db", db, *x], capture_output=True, text=True, check=True).stdout
        run("say", "--as", "codex-beast", "--to", "workshop", "PR is green")
        run("say", "--as", "will", "--to", "kite", "draw it")
        out = [json.loads(l) for l in run("inbox", "--for", "workshop", "--mark", "rivet").splitlines()]
        self.assertEqual([m["text"] for m in out], ["PR is green"])
        again = [json.loads(l) for l in run("inbox", "--for", "workshop").splitlines()]
        self.assertEqual(again[0]["seen_by"], ["rivet"])


if __name__ == "__main__":
    unittest.main()
