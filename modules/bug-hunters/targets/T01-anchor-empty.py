
        def _kind_date_anchor(base_kind):
            # C100-03a (Antigravity): only the anchors of fields the audience reads: a restricted measure's anchor made a
            # public locality question ambiguous, and named the anchor in the refusal. PR136-AG-01 (Antigravity): and only an
            # anchor no field the audience can't read reads on this kind (_anchor_open): a public measure anchored on
            # event.ref_date, which a restricted field reads, chose it, so a public member.ref_date in the question let Q8's
            # attribute-name check pass while the join read the restricted date (and its conflicts and ambiguity answered
            # for it). Every field reading it counts, approved or not (an incomplete restricted definition still says the
            # attribute is restricted; fail closed). An anchor no field reads stays the measure's own, as Q8 gives it.
            aud = req["audience"]

            def _anchor_open(a):
                return all(_readable_field(conn, n, aud) for (n,) in conn.execute(
                    "SELECT field FROM sem_fields WHERE entity_kind = ? AND source_attr = ?", (base_kind, a)))
            mod_anchors = sorted({r[0] for r in conn.execute(
                "SELECT DISTINCT period_anchor, field FROM sem_fields WHERE entity_kind = ? AND approval = 'approved'"
                " AND period_anchor IS NOT NULL", (base_kind,))
                if r[0] and _source_type(conn, r[0]) == "date" and _readable_field(conn, r[1], aud) and _anchor_open(r[0])})
            chosen = req.get("anchor")
            if chosen and _source_type(conn, chosen) == "date" and _anchor_open(chosen) and conn.execute(
                    "SELECT 1 FROM sem_fields WHERE entity_kind = ? AND approval = 'approved'"
                    " AND (source_attr = ? OR period_anchor = ?) LIMIT 1", (base_kind, chosen, chosen)).fetchone():
                return chosen
            if len(mod_anchors) == 1:
                return mod_anchors[0]
