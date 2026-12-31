            # for it). Every field reading it counts, approved or not (an incomplete restricted definition still says the
            # attribute is restricted; fail closed). PR136-R2-01 (Antigravity): and an anchor no field reads on this kind is
            # closed too (deny by default): all() over no fields was True, so a public measure anchored on an unmapped
            # event.ref_date made the join read it (rows that moved with it, a conflict and an ambiguity oracle), even with
            # no date in the question. Closed below the widest audience, as an unknown name is (the widest keeps the
            # steward's conflict and ambiguity diagnostics). A field still being defined counts as a reader, as above, so
            # a restricted audience keeps the anchor its own incomplete restricted field reads. This is an intermediate
            # kind's anchor only: the fact's own anchor stays the measure's, as Q8 gives it.
            aud = req["audience"]
            widest = aud == max(AUDIENCE, key=AUDIENCE.get)

            def _anchor_open(a):
                readers = [n for (n,) in conn.execute(
                    "SELECT field FROM sem_fields WHERE entity_kind = ? AND source_attr = ?", (base_kind, a))]
                return (bool(readers) or widest) and all(_readable_field(conn, n, aud) for n in readers)
            mod_anchors = sorted({r[0] for r in conn.execute(
                "SELECT DISTINCT period_anchor, field FROM sem_fields WHERE entity_kind = ? AND approval = 'approved'"
                " AND period_anchor IS NOT NULL", (base_kind,))
                if r[0] and _source_type(conn, r[0]) == "date" and _readable_field(conn, r[1], aud) and _anchor_open(r[0])})
            chosen = req.get("anchor")
            if chosen and _source_type(conn, chosen) == "date" and _anchor_open(chosen) and conn.execute(
