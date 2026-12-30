def _batch_readable(conn, batch, audience):
    """Every row a batch delivered and every hold the engine wrote for it (NB63 round 5: an engine hold names a row the
    intake never carried) passes the entity and attribute gates for `audience`. C100-04 (Antigravity): every model entity
    with a gate of its own (surfaces too) is checked entity by entity, never deduplicated on (kind, attr): an open
    surface stood in for an unlisted one on the same attribute; and each row passes with its own value, the reading the
    row would give, so a held gate value the audience can't read closes the batch."""
    if not batch:
        return False
    seen = set()
    for ent, attr, val in conn.execute("SELECT DISTINCT entity, attr, value FROM intake WHERE batch_id = ? UNION"
                                       " SELECT DISTINCT entity, attr, value FROM holds WHERE batch_id = ?", (batch, batch)).fetchall():
        kind = _ref_kind(ent)
        # PR136-R3-02 (Antigravity): every model entity is read with its row's value, so a held code on a kind: or a
        # folder: row reaches R2-03's code check
        per_entity = kind in GATE_ATTRS or kind in ("flag", "term", "edge", "surface") or kind in MODEL_ENTITY_KINDS
        key = (ent, attr, val) if per_entity else (kind, attr)
        if key in seen:
            continue
        seen.add(key)
        if not (_listable(conn, ent, audience) and _attr_readable(conn, ent, attr, audience, value=val if per_entity else None)):
            return False
        # PR136-R3-03 (Antigravity): a row the batch left unapproved is read as an unapproved display row is, through the
        # whole history (_pending_row_readable): another pending batch restricting the entity, or a field its chain reads,
        # closed the row itself but not this batch's receipt. PR136-R4-01: unapproved as _gate_row reads it, so a
        # rejected row and an engine hold (in holds, never in the store) count too
        if kind in MODEL_ENTITY_KINDS and conn.execute(
                "SELECT 1 FROM store WHERE admitted_in = ? AND entity = ? AND approval != 'approved'"
                " UNION ALL SELECT 1 FROM holds WHERE batch_id = ? AND entity = ? LIMIT 1", (batch, ent, batch, ent)).fetchone() \
                and not _pending_row_readable(conn, ent, audience):
            return False
        # PR136-AG-04b (Antigravity): a reference value (audience-refs.csv) the audience would see as a placeholder is a
        # name the receipt would quote: a batch carrying field:paid deprecated_by=secret_field showed it
        if (kind, _attr_name(attr)) in AUDIENCE_REFS and _ref_shown(conn, ent, attr, val, audience) != val:
            return False
    return True
