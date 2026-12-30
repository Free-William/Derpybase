        if tree["op"] != "sum":
            raise ValueError("a Sankey needs an additive measure (a sum); %s is %s" % (spec["measure"], tree["op"]))
        self.fact, self.vcol = tree["table"], tree["column"]
        self.steps = [b._find_col(ir, s) for s in spec["steps"]]
        self.tt, self.tc = b._find_col(ir, spec["time"])
        rows = self.fact_rows()
        tot = [{} for _ in self.steps]
        pairs = [set() for _ in self.steps[1:]]
        for r in rows:
            for i, k in enumerate(r["kv"]):
                tot[i][k] = tot[i].get(k, 0) + max(0, r["v"])
            for i in range(len(self.steps) - 1):
                if r["v"] > 0:
                    pairs[i].add((r["kv"][i], r["kv"][i + 1]))
        self.order = [sorted(t, key=lambda k: (-t[k], k)) for t in tot]
        self.pairs_out = [sorted(p, key=lambda ab: (self.order[i].index(ab[0]), self.order[i + 1].index(ab[1])))
                          for i, p in enumerate(pairs)]
        self.months = sorted(r[self.tc["name"]] for r in self.tt["rows"])
        self.maturity = {r[self.tc["name"]]: r.get("maturity") for r in self.tt["rows"]}
        self.rows = rows

# ... layout() ...
        # +500 beside an OP -200 summed to 300, and scaled by 300 the IP node ran 917 units down a 560-unit sheet). A
        # negative flow isn't drawn (pos), and the sheet says so (note); the title keeps the signed total
        nv = {(i, k): cx.measure(age, {i: k}) for i, order in enumerate(sk.order) for k in order}
        # and the flows: a node is drawn as tall as its positive flows out or in when they're taller than its net
        # (PR130-R2-AG-02, Antigravity: AA IP +500 / OP -200 nets to 300, but its +500 ribbon ran off the sheet)
        fvs = [{ab: cx.measure(age, {i: ab[0], i + 1: ab[1]}) for ab in pairs} for i, pairs in enumerate(sk.pairs_out)]
        dv = {}
        for i, order in enumerate(sk.order):
            for k in order:
                outs = [cx.mx(v, 0) for (a, _b), v in fvs[i].items() if a == k] if i < len(fvs) else []
                ins = [cx.mx(v, 0) for (_a, bb), v in fvs[i - 1].items() if bb == k] if i > 0 else []
                d = cx.mx(nv[(i, k)], 0)
                for side in (outs, ins):
                    if side:
                        d = cx.top(d, cx.add(*side))
                dv[(i, k)] = d
        TD = T
        for i, order in enumerate(sk.order):
            TD = cx.top(TD, cx.add(*[dv[(i, k)] for k in order]) if order else 0)
        negs = list(nv.values()) + [v for f in fvs for v in f.values()]
        P.append(("open", dx, dy, GOP[age], cx.pos(T)))
        # ... nodes and ribbons drawn ...
                    P.append(("label", colx(i) + NW + 8, cx.lin(h, 0.5, 7), y, sk.label(i, k)[:34], cx.money(v), cx.pos(cx.lin(h, 1, -15))))
        if front:
            tot = cx.measure(0, {})
            P.append(("title", cx.month(0), cx.money(tot)))
            P.append(("note", "Includes negative flows; they are not drawn, and the total nets them.", cx.anyneg(negs)))
        P.append(("close",))
