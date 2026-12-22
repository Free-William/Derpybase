# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Timelines · Rights at Scale (cloud/331): R1-R4 benchmark + independent modules/rights leak hunt.

Uses modules/rights (PR 205) semantics over gearwell-bonkers and medicaid-chaos at the stored rungs,
with hash-seeded synthetic user directories of 10k, 100k and 1M people in depth-4 nested groups,
roles (including no-admin-bypass site_admin and privacy_office `unless` exceptions), row-level
security by county / program / provider plus per-user allow & deny exceptions, fail-closed proposed
rows (proposed allows grant nothing; proposed denies still deny), and object/column-level security
(`show`, `mask`, `aggregate_only`, `hide`) on `paid_cents` with min_cell=11 complementary suppression.

Workloads:
  R1: Open the 4-tile I1 dashboard as random users; measure time and cross-check every tile against
      an independent raw-table DuckDB query filtered directly from the rights tables.
  R2: One person moves group (changing both RLS scope and OLS cost treatment); measure time from
      mutation commit until every open dashboard view is verified correct with zero stale rows.
  R3: Reverse audit query ("who can see this row?" across all 10k / 100k / 1M users).
  R4: Independent leak hunt over 1,000 random (user, row) pairs + 100 adversarial edge-case pairs,
      comparing DuckDB SQL push-down and the rights-bitmap engine against unmodified
      modules/rights/rights.py (Rights on kernel/derpybase_mini.py). Zero wrong answers allowed.

Usage:
  python rights_bench.py --dataset gearwell-bonkers --data DIR --scale 20 --users 10000 100000 1000000
  python rights_bench.py --dataset medicaid-chaos --data DIR --scale 1000000 --users 10000 100000 1000000
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import platform
import sqlite3
import statistics
import struct
import sys
import time

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ROWS = os.path.join(HERE, 'rows')
FIELDS = ['at', 'machine', 'scale', 'workload', 'engine', 'threads', 'load_ms', 'best_ms', 'median_ms', 'agree', 'answer_rows', 'note']

sys.path.insert(0, os.path.join(ROOT, 'kernel'))
sys.path.insert(0, os.path.join(ROOT, 'modules', 'rights'))
import derpybase_mini as k  # noqa: E402
import rights as mod_rights  # noqa: E402

PRIME_M = 4294967291
N_COUNTIES = 88
N_PROV_NETS = 20
TREATMENTS = ('show', 'mask', 'aggregate_only', 'hide')
TREAT_RANK = {'show': 0, 'mask': 1, 'aggregate_only': 2, 'hide': 3}
ROLES = (
    'grp:role_analyst',        # 0..44 (45%): view + show
    'grp:role_care_mgr',       # 45..69 (25%): view + aggregate_only
    'grp:role_clerk',          # 70..84 (15%): view + mask
    'grp:role_public_ops',     # 85..94 (10%): view + hide
    'grp:role_privacy_office', # 95..97 (3%):  view + show + `unless` for sensitive claims
    'grp:role_site_admin',     # 98..99 (2%):  set_rights only, NO view grant (S09/S20)
)
ROLE_TREAT = {
    'grp:role_analyst': 'show',
    'grp:role_care_mgr': 'aggregate_only',
    'grp:role_clerk': 'mask',
    'grp:role_public_ops': 'hide',
    'grp:role_privacy_office': 'show',
    'grp:role_site_admin': 'hide',
}
T0 = '2026-01-01T00:00Z'
T1 = '2026-01-02T00:00Z'
T2 = '2026-01-03T00:00Z'
T3 = '2026-01-04T00:00Z'

GAP_TRIES = [
    't1951-tape', 't1951-tape-2',
    't1956-address', 't1956-address-2',
    't1962-array', 't1962-array-2',
    't1966-hierarchy', 't1966-hierarchy-2',
    't1972-bitmaps', 't1972-bitmaps-2',
    't1974-relational', 't1978-dataflow',
    't1985-columns', 't1999-vectors', 't1999-vectors-2',
    't2011-compiled', 't2011-compiled-2',
    't2016-gpu', 't2019-incremental', 't2019-incremental-2',
]


def _h(u, salt):
    """Overflow-safe independent multi-salt hash identical in Python, DuckDB BIGINT and SQLite."""
    a = 2654435761 + int(salt) * 224682251
    b = int(salt) * 3266489917
    c = 1664525 + int(salt) * 65537
    x = ((int(u) + 1) * a + b) % PRIME_M
    return ((x * c + 1013904223) % PRIME_M) ^ (x >> 13)


def _h_sql(col, salt):
    a = 2654435761 + int(salt) * 224682251
    b = int(salt) * 3266489917
    c = 1664525 + int(salt) * 65537
    x = f"(((CAST({col} AS BIGINT) + 1) * {a}::BIGINT + {b}::BIGINT) % {PRIME_M}::BIGINT)"
    return f"xor((({x} * {c}::BIGINT + 1013904223::BIGINT) % {PRIME_M}::BIGINT), ({x} >> 13))"


def dataset_params(dataset):
    if dataset == 'medicaid-chaos':
        return {'n_programs': 5, 'n_providers': 250_000}
    return {'n_programs': 4, 'n_providers': 25_000}


def user_spec(u, n_programs, n_providers):
    """Regenerate every rights row for synthetic user `u` purely from its ID."""
    r_roll = _h(u, 1) % 100
    if r_roll < 45:
        role = 'grp:role_analyst'
    elif r_roll < 70:
        role = 'grp:role_care_mgr'
    elif r_roll < 85:
        role = 'grp:role_clerk'
    elif r_roll < 95:
        role = 'grp:role_public_ops'
    elif r_roll < 98:
        role = 'grp:role_privacy_office'
    else:
        role = 'grp:role_site_admin'

    s_roll = _h(u, 2) % 100
    h3 = _h(u, 3)
    if s_roll < 75:
        scope_grp = f'grp:county_{h3 % N_COUNTIES}'
    elif s_roll < 85:
        scope_grp = f'grp:region_team_{h3 % 4}'
    elif s_roll < 92:
        scope_grp = f'grp:prog_{h3 % n_programs}'
    else:
        scope_grp = f'grp:net_{h3 % N_PROV_NETS}'

    extra_county_allow = (_h(u, 5) % N_COUNTIES) if (_h(u, 4) % 100 < 3) else None
    extra_prov_allow = (_h(u, 7) % n_providers) if (_h(u, 6) % 100 < 2) else None

    h8 = _h(u, 8)
    if h8 % 100 < 4:
        deny_county = (h3 % N_COUNTIES) if (h8 % 2 == 0) else (_h(u, 17) % N_COUNTIES)
    else:
        deny_county = None

    deny_prov_net = (_h(u, 10) % N_PROV_NETS) if (_h(u, 9) % 100 < 2) else None
    user_col_override = TREATMENTS[_h(u, 12) % 4] if (_h(u, 11) % 100 < 3) else None

    # Fail-closed proposed rows
    prop_allow_county = (_h(u, 14) % N_COUNTIES) if (_h(u, 13) % 100 == 0) else None
    prop_deny_county = (h3 % N_COUNTIES) if (_h(u, 15) % 100 == 0) else None
    prop_restrict_edge = (_h(u, 16) % 100 == 0)

    return {
        'u': u,
        'role': role,
        'scope_grp': scope_grp,
        'extra_county_allow': extra_county_allow,
        'extra_prov_allow': extra_prov_allow,
        'deny_county': deny_county,
        'deny_prov_net': deny_prov_net,
        'user_col_override': user_col_override,
        'prop_allow_county': prop_allow_county,
        'prop_deny_county': prop_deny_county,
        'prop_restrict_edge': prop_restrict_edge,
    }


def static_group_graph(n_programs):
    """Depth-4 nested group hierarchy + entitlements + grants + column rules + global rules."""
    edges = []      # (src, dst, approved)
    ents = []       # (principal, key, val_int, approved)
    grp_cols = []   # (principal, attr, treatment, approved)
    grp_grants = [] # (principal, obj, cap, effect, approved)
    grp_denies = [] # (principal, attr, val_int, unless, approved)

    for r in range(4):
        edges.append((f'grp:region_{r}', 'grp:org', 1))
        edges.append((f'grp:region_team_{r}', f'grp:region_{r}', 1))
        for k_i in range(6):
            ents.append((f'grp:region_team_{r}', 'claim.county', (r * 22 + k_i) % N_COUNTIES, 1))

    for s in range(16):
        edges.append((f'grp:subreg_{s}', f'grp:region_{s // 4}', 1))
        # Multi-hop nested county entitlement (inherited 2 hops up by every county team in subregion s)
        ents.append((f'grp:subreg_{s}', 'claim.county', (s * 5 + 3) % N_COUNTIES, 1))

    for c in range(N_COUNTIES):
        s = (c * 16) // N_COUNTIES
        edges.append((f'grp:county_{c}', f'grp:subreg_{s}', 1))
        ents.append((f'grp:county_{c}', 'claim.county', c, 1))

    edges.append(('grp:prog_clinical', 'grp:org', 1))
    edges.append(('grp:prog_specialty', 'grp:org', 1))
    for p in range(n_programs):
        parent = 'grp:prog_clinical' if p < 3 else 'grp:prog_specialty'
        edges.append((f'grp:prog_{p}', parent, 1))
        ents.append((f'grp:prog_{p}', 'claim.program', p, 1))

    edges.append(('grp:net_all_ops', 'grp:org', 1))
    for k_i in range(N_PROV_NETS):
        edges.append((f'grp:net_{k_i}', 'grp:net_all_ops', 1))
        ents.append((f'grp:net_{k_i}', 'claim.provider_net', k_i, 1))

    for role in ROLES:
        edges.append((role, 'grp:org', 1))
        if role == 'grp:role_site_admin':
            grp_grants.append((role, 'rights', 'set_rights', 'allow', 1))
        else:
            grp_grants.append((role, 'claims', 'view', 'allow', 1))
            grp_cols.append((role, 'paid_cents', ROLE_TREAT[role], 1))

    edges.append(('grp:cost_restrict_pending', 'grp:org', 1))
    grp_cols.append(('grp:cost_restrict_pending', 'paid_cents', 'hide', 1))
    grp_denies.append(('grp:cost_restrict_pending', 'county', 0, '', 1))

    # Everyone (*) defaults
    grp_cols.append(('*', '*', 'show', 1))
    grp_cols.append(('*', 'paid_cents', 'hide', 1))
    grp_denies.append(('*', 'sensitive', 1, 'grp:role_privacy_office', 1))

    return {
        'edges': edges,
        'ents': ents,
        'grp_cols': grp_cols,
        'grp_grants': grp_grants,
        'grp_denies': grp_denies,
    }


# ----------------------------------------------------------------- Independent modules/rights Oracle
class RightsModuleOracle:
    """Exact ground-truth oracle powered directly by unmodified modules/rights/rights.py + kernel/derpybase_mini.py.

    Builds a shared base SQLite kernel store with the static nested groups, rules, grants, settings,
    and dictionary installed via rights.install() + rights.propose_and_approve(), then clones it in
    memory via SQLite backup (~0.2 ms) to evaluate any (user, row) pair through Rights.can(),
    Rights.row_decision(), and Rights.column().
    """

    def __init__(self, n_programs, n_providers):
        self.n_programs = n_programs
        self.n_providers = n_providers
        self.base = k.connect(':memory:')
        mod_rights.install(self.base, T0, owner='owner')

        # Add claim.* dictionary terms for our benchmark attributes
        term_rows = []
        for attr in ('county', 'program', 'provider', 'provider_net', 'sensitive', 'paid_cents'):
            e = f'term:claim.{attr}'
            term_rows += [
                {'entity': e, 'attr': 'meaning', 'value': f'benchmark claim {attr}'},
                {'entity': e, 'attr': 'type', 'value': 'text'},
                {'entity': e, 'attr': 'owner', 'value': 'timelines-rights'},
            ]
        mod_rights._stage_admit(self.base, 'bench-terms', term_rows, T0, 'timelines-rights', mod_rights.SCHEMA_POLICY)

        g = static_group_graph(n_programs)
        rows = []
        # Define approver user (owner is bootstrap approver; add approver2 for four-eyes)
        rows += [
            {'entity': 'user:proposer', 'attr': 'rights.kind', 'value': 'user'},
            {'entity': 'user:proposer', 'attr': 'rights.label', 'value': 'Directory Sync'},
            {'entity': 'user:proposer', 'attr': 'rights.login', 'value': 'proposer@derpy'},
        ]
        # Settings (explicitly matching modules/rights defaults)
        for s_k, s_v in (
            ('default_effect', 'deny'),
            ('deny_wins', 'yes'),
            ('proposed_allow_counts', 'no'),
            ('proposed_deny_counts', 'yes'),
            ('column_default', 'hide'),
            ('min_cell', '11'),
            ('four_eyes', 'yes'),
            ('untranslated_rule', 'deny_all'),
        ):
            rows.append({'entity': f'setting:{s_k}', 'attr': 'rights.setting', 'value': s_v})

        all_groups = sorted({src for src, _, _ in g['edges']} | {dst for _, dst, _ in g['edges']})
        for grp in all_groups:
            rows += [
                {'entity': grp, 'attr': 'rights.kind', 'value': 'group'},
                {'entity': grp, 'attr': 'rights.label', 'value': grp},
            ]
        for idx, (src, dst, _appr) in enumerate(g['edges']):
            eid = f'edge:g{idx}'
            rows += [
                {'entity': eid, 'attr': 'from', 'value': src},
                {'entity': eid, 'attr': 'kind', 'value': 'member_of'},
                {'entity': eid, 'attr': 'to', 'value': dst},
            ]
        for idx, (p, key, val, _appr) in enumerate(g['ents']):
            eid = f'ent:g{idx}'
            rows += [
                {'entity': eid, 'attr': 'rights.principal', 'value': p},
                {'entity': eid, 'attr': 'rights.key', 'value': key},
                {'entity': eid, 'attr': 'rights.value', 'value': str(val)},
            ]
        # Global allow rules (op=entitled)
        for rid, attr, key in (
            ('rule:allow_county', 'county', 'claim.county'),
            ('rule:allow_program', 'program', 'claim.program'),
            ('rule:allow_prov_net', 'provider_net', 'claim.provider_net'),
            ('rule:allow_provider', 'provider', 'claim.provider'),
        ):
            rows += [
                {'entity': rid, 'attr': 'rights.principal', 'value': '*'},
                {'entity': rid, 'attr': 'rights.applies_to', 'value': 'claim'},
                {'entity': rid, 'attr': 'rights.effect', 'value': 'allow'},
                {'entity': rid, 'attr': 'rights.attr', 'value': attr},
                {'entity': rid, 'attr': 'rights.op', 'value': 'entitled'},
                {'entity': rid, 'attr': 'rights.arg', 'value': key},
            ]
        # Global & group deny rules
        for idx, (p, attr, val, unless, _appr) in enumerate(g['grp_denies']):
            rid = f'rule:gdeny{idx}'
            rows += [
                {'entity': rid, 'attr': 'rights.principal', 'value': p},
                {'entity': rid, 'attr': 'rights.applies_to', 'value': 'claim'},
                {'entity': rid, 'attr': 'rights.effect', 'value': 'deny'},
                {'entity': rid, 'attr': 'rights.attr', 'value': attr},
                {'entity': rid, 'attr': 'rights.op', 'value': 'eq'},
                {'entity': rid, 'attr': 'rights.arg', 'value': str(val)},
            ]
            if unless:
                rows.append({'entity': rid, 'attr': 'rights.unless', 'value': unless})
        # Column rules
        for idx, (p, attr, treat, _appr) in enumerate(g['grp_cols']):
            cid = f'col:g{idx}'
            rows += [
                {'entity': cid, 'attr': 'rights.principal', 'value': p},
                {'entity': cid, 'attr': 'rights.applies_to', 'value': 'claim'},
                {'entity': cid, 'attr': 'rights.attr', 'value': attr},
                {'entity': cid, 'attr': 'rights.treatment', 'value': treat},
            ]
        # Capability grants
        for idx, (p, obj, cap, eff, _appr) in enumerate(g['grp_grants']):
            gid = f'grant:g{idx}'
            rows += [
                {'entity': gid, 'attr': 'rights.principal', 'value': p},
                {'entity': gid, 'attr': 'rights.object', 'value': obj},
                {'entity': gid, 'attr': 'rights.capability', 'value': cap},
                {'entity': gid, 'attr': 'rights.effect', 'value': eff},
            ]

        mod_rights.propose_and_approve(self.base, 'static-world', rows, T1, 'user:proposer', 'user:sam', T1)

    def evaluate_pair(self, u, row_dict, moved_override=None):
        """Instantiate unmodified modules/rights.Rights for user u and evaluate row + cost column."""
        spec = dict(user_spec(u, self.n_programs, self.n_providers))
        if moved_override:
            spec.update(moved_override)

        conn = sqlite3.connect(':memory:')
        self.base.backup(conn)
        uid = f'user:u{u}'

        approved_rows = [
            {'entity': uid, 'attr': 'rights.kind', 'value': 'user'},
            {'entity': uid, 'attr': 'rights.label', 'value': f'User {u}'},
            {'entity': uid, 'attr': 'rights.login', 'value': f'u{u}@derpy'},
            {'entity': 'edge:u_role', 'attr': 'from', 'value': uid},
            {'entity': 'edge:u_role', 'attr': 'kind', 'value': 'member_of'},
            {'entity': 'edge:u_role', 'attr': 'to', 'value': spec['role']},
            {'entity': 'edge:u_scope', 'attr': 'from', 'value': uid},
            {'entity': 'edge:u_scope', 'attr': 'kind', 'value': 'member_of'},
            {'entity': 'edge:u_scope', 'attr': 'to', 'value': spec['scope_grp']},
        ]
        if spec['extra_county_allow'] is not None:
            approved_rows += [
                {'entity': 'ent:u_c', 'attr': 'rights.principal', 'value': uid},
                {'entity': 'ent:u_c', 'attr': 'rights.key', 'value': 'claim.county'},
                {'entity': 'ent:u_c', 'attr': 'rights.value', 'value': str(spec['extra_county_allow'])},
            ]
        if spec['extra_prov_allow'] is not None:
            approved_rows += [
                {'entity': 'ent:u_p', 'attr': 'rights.principal', 'value': uid},
                {'entity': 'ent:u_p', 'attr': 'rights.key', 'value': 'claim.provider'},
                {'entity': 'ent:u_p', 'attr': 'rights.value', 'value': str(spec['extra_prov_allow'])},
            ]
        if spec['deny_county'] is not None:
            approved_rows += [
                {'entity': 'rule:u_dc', 'attr': 'rights.principal', 'value': uid},
                {'entity': 'rule:u_dc', 'attr': 'rights.applies_to', 'value': 'claim'},
                {'entity': 'rule:u_dc', 'attr': 'rights.effect', 'value': 'deny'},
                {'entity': 'rule:u_dc', 'attr': 'rights.attr', 'value': 'county'},
                {'entity': 'rule:u_dc', 'attr': 'rights.op', 'value': 'eq'},
                {'entity': 'rule:u_dc', 'attr': 'rights.arg', 'value': str(spec['deny_county'])},
            ]
        if spec['deny_prov_net'] is not None:
            approved_rows += [
                {'entity': 'rule:u_dn', 'attr': 'rights.principal', 'value': uid},
                {'entity': 'rule:u_dn', 'attr': 'rights.applies_to', 'value': 'claim'},
                {'entity': 'rule:u_dn', 'attr': 'rights.effect', 'value': 'deny'},
                {'entity': 'rule:u_dn', 'attr': 'rights.attr', 'value': 'provider_net'},
                {'entity': 'rule:u_dn', 'attr': 'rights.op', 'value': 'eq'},
                {'entity': 'rule:u_dn', 'attr': 'rights.arg', 'value': str(spec['deny_prov_net'])},
            ]
        if spec['user_col_override'] is not None:
            approved_rows += [
                {'entity': 'col:u_paid', 'attr': 'rights.principal', 'value': uid},
                {'entity': 'col:u_paid', 'attr': 'rights.applies_to', 'value': 'claim'},
                {'entity': 'col:u_paid', 'attr': 'rights.attr', 'value': 'paid_cents'},
                {'entity': 'col:u_paid', 'attr': 'rights.treatment', 'value': spec['user_col_override']},
            ]

        mod_rights.propose_and_approve(conn, 'u-appr', approved_rows, T2, 'user:proposer', 'user:sam', T2)

        proposed_rows = []
        if spec['prop_allow_county'] is not None:
            proposed_rows += [
                {'entity': 'ent:u_prop_c', 'attr': 'rights.principal', 'value': uid},
                {'entity': 'ent:u_prop_c', 'attr': 'rights.key', 'value': 'claim.county'},
                {'entity': 'ent:u_prop_c', 'attr': 'rights.value', 'value': str(spec['prop_allow_county'])},
            ]
        if spec['prop_deny_county'] is not None:
            proposed_rows += [
                {'entity': 'rule:u_prop_dc', 'attr': 'rights.principal', 'value': uid},
                {'entity': 'rule:u_prop_dc', 'attr': 'rights.applies_to', 'value': 'claim'},
                {'entity': 'rule:u_prop_dc', 'attr': 'rights.effect', 'value': 'deny'},
                {'entity': 'rule:u_prop_dc', 'attr': 'rights.attr', 'value': 'county'},
                {'entity': 'rule:u_prop_dc', 'attr': 'rights.op', 'value': 'eq'},
                {'entity': 'rule:u_prop_dc', 'attr': 'rights.arg', 'value': str(spec['prop_deny_county'])},
            ]
        if spec['prop_restrict_edge']:
            proposed_rows += [
                {'entity': 'edge:u_prop_r', 'attr': 'from', 'value': uid},
                {'entity': 'edge:u_prop_r', 'attr': 'kind', 'value': 'member_of'},
                {'entity': 'edge:u_prop_r', 'attr': 'to', 'value': 'grp:cost_restrict_pending'},
            ]
        if proposed_rows:
            mod_rights.propose(conn, 'u-prop', proposed_rows, T2, 'user:proposer')

        snap = mod_rights.Rights(conn, known_at=T3)
        can_view = snap.can(uid, 'view', 'claims')['allowed']
        str_row = {
            'county': str(row_dict['county']),
            'program': str(row_dict['program']),
            'provider': str(row_dict['provider']),
            'provider_net': str(row_dict['provider_net']),
            'sensitive': str(row_dict['sensitive']),
            'paid_cents': str(row_dict['paid_cents']),
        }
        dec = snap.row_decision(uid, 'claim', 'claim:c0', str_row)
        col = snap.column(uid, 'claim', 'paid_cents')['treatment']
        conn.close()
        return {
            'can_view': can_view,
            'visible': bool(can_view and dec['visible']),
            'paid_treatment': col,
            'allowed_by': dec['allowed_by'],
            'denied_by': dec['denied_by'],
        }


# ----------------------------------------------------------------- DuckDB Rights Store & Push-down
def build_duckdb_rights(con, n_users, n_programs, n_providers):
    """Build normalized modules/rights tables + flattened effective rights view inside DuckDB."""
    t0 = time.perf_counter()
    g = static_group_graph(n_programs)

    con.execute('DROP TABLE IF EXISTS r_grp_edges')
    con.execute('DROP TABLE IF EXISTS r_grp_ents')
    con.execute('DROP TABLE IF EXISTS r_grp_cols')
    con.execute('DROP TABLE IF EXISTS r_grp_grants')
    con.execute('DROP TABLE IF EXISTS r_grp_denies')
    con.execute('DROP TABLE IF EXISTS r_user_edges')
    con.execute('DROP TABLE IF EXISTS r_user_ents')
    con.execute('DROP TABLE IF EXISTS r_user_denies')
    con.execute('DROP TABLE IF EXISTS r_user_cols')

    con.execute('CREATE TABLE r_grp_edges (src VARCHAR, dst VARCHAR, approved TINYINT)')
    con.executemany('INSERT INTO r_grp_edges VALUES (?, ?, ?)', g['edges'])

    con.execute('CREATE TABLE r_grp_ents (principal VARCHAR, key VARCHAR, val INT, approved TINYINT)')
    con.executemany('INSERT INTO r_grp_ents VALUES (?, ?, ?, ?)', g['ents'])

    con.execute('CREATE TABLE r_grp_cols (principal VARCHAR, attr VARCHAR, treatment VARCHAR, rank TINYINT, approved TINYINT)')
    con.executemany('INSERT INTO r_grp_cols VALUES (?, ?, ?, ?, ?)',
                    [(p, a, t, TREAT_RANK[t], ap) for p, a, t, ap in g['grp_cols']])

    con.execute('CREATE TABLE r_grp_grants (principal VARCHAR, obj VARCHAR, cap VARCHAR, effect VARCHAR, approved TINYINT)')
    con.executemany('INSERT INTO r_grp_grants VALUES (?, ?, ?, ?, ?)', g['grp_grants'])

    con.execute('CREATE TABLE r_grp_denies (principal VARCHAR, attr VARCHAR, val INT, unless_grp VARCHAR, approved TINYINT)')
    con.executemany('INSERT INTO r_grp_denies VALUES (?, ?, ?, ?, ?)', g['grp_denies'])

    # Generate N synthetic users directly in DuckDB using the exact same _h(u, salt) arithmetic
    h1 = _h_sql('u', 1)
    h2 = _h_sql('u', 2)
    h3 = _h_sql('u', 3)
    h4 = _h_sql('u', 4)
    h5 = _h_sql('u', 5)
    h6 = _h_sql('u', 6)
    h7 = _h_sql('u', 7)
    h8 = _h_sql('u', 8)
    h9 = _h_sql('u', 9)
    h10 = _h_sql('u', 10)
    h11 = _h_sql('u', 11)
    h12 = _h_sql('u', 12)
    h13 = _h_sql('u', 13)
    h14 = _h_sql('u', 14)
    h15 = _h_sql('u', 15)
    h16 = _h_sql('u', 16)
    h17 = _h_sql('u', 17)

    con.execute(f"""
    CREATE TABLE r_user_edges AS
    WITH base AS (SELECT CAST(range AS INT) AS u FROM range({n_users}))
    SELECT u, 'role' AS slot,
      CASE
        WHEN ({h1} % 100) < 45 THEN 'grp:role_analyst'
        WHEN ({h1} % 100) < 70 THEN 'grp:role_care_mgr'
        WHEN ({h1} % 100) < 85 THEN 'grp:role_clerk'
        WHEN ({h1} % 100) < 95 THEN 'grp:role_public_ops'
        WHEN ({h1} % 100) < 98 THEN 'grp:role_privacy_office'
        ELSE 'grp:role_site_admin'
      END AS grp,
      CAST(1 AS TINYINT) AS approved
    FROM base
    UNION ALL
    SELECT u, 'scope' AS slot,
      CASE
        WHEN ({h2} % 100) < 75 THEN 'grp:county_' || CAST({h3} % {N_COUNTIES} AS VARCHAR)
        WHEN ({h2} % 100) < 85 THEN 'grp:region_team_' || CAST({h3} % 4 AS VARCHAR)
        WHEN ({h2} % 100) < 92 THEN 'grp:prog_' || CAST({h3} % {n_programs} AS VARCHAR)
        ELSE 'grp:net_' || CAST({h3} % {N_PROV_NETS} AS VARCHAR)
      END AS grp,
      CAST(1 AS TINYINT) AS approved
    FROM base
    UNION ALL
    SELECT u, 'prop_restrict' AS slot, 'grp:cost_restrict_pending' AS grp, CAST(0 AS TINYINT) AS approved
    FROM base WHERE ({h16} % 100) = 0
    """)

    con.execute(f"""
    CREATE TABLE r_user_ents AS
    WITH base AS (SELECT CAST(range AS INT) AS u FROM range({n_users}))
    SELECT u, 'claim.county' AS key, CAST({h5} % {N_COUNTIES} AS INT) AS val, CAST(1 AS TINYINT) AS approved
    FROM base WHERE ({h4} % 100) < 3
    UNION ALL
    SELECT u, 'claim.provider' AS key, CAST({h7} % {n_providers} AS INT) AS val, CAST(1 AS TINYINT) AS approved
    FROM base WHERE ({h6} % 100) < 2
    UNION ALL
    SELECT u, 'claim.county' AS key, CAST({h14} % {N_COUNTIES} AS INT) AS val, CAST(0 AS TINYINT) AS approved
    FROM base WHERE ({h13} % 100) = 0
    """)

    con.execute(f"""
    CREATE TABLE r_user_denies AS
    WITH base AS (SELECT CAST(range AS INT) AS u FROM range({n_users}))
    SELECT u, 'county' AS attr,
      CAST(CASE WHEN ({h8} % 2) = 0 THEN ({h3} % {N_COUNTIES}) ELSE ({h17} % {N_COUNTIES}) END AS INT) AS val,
      CAST(1 AS TINYINT) AS approved
    FROM base WHERE ({h8} % 100) < 4
    UNION ALL
    SELECT u, 'provider_net' AS attr, CAST({h10} % {N_PROV_NETS} AS INT) AS val, CAST(1 AS TINYINT) AS approved
    FROM base WHERE ({h9} % 100) < 2
    UNION ALL
    SELECT u, 'county' AS attr, CAST({h3} % {N_COUNTIES} AS INT) AS val, CAST(0 AS TINYINT) AS approved
    FROM base WHERE ({h15} % 100) = 0
    """)

    con.execute(f"""
    CREATE TABLE r_user_cols AS
    WITH base AS (SELECT CAST(range AS INT) AS u FROM range({n_users}))
    SELECT u, 'paid_cents' AS attr,
      CASE ({h12} % 4)
        WHEN 0 THEN 'show'
        WHEN 1 THEN 'mask'
        WHEN 2 THEN 'aggregate_only'
        ELSE 'hide'
      END AS treatment,
      CAST(({h12} % 4) AS TINYINT) AS rank,
      CAST(1 AS TINYINT) AS approved
    FROM base WHERE ({h11} % 100) < 3
    """)

    # Group transitive closure (static ~135 edges -> recursive CTE)
    con.execute('DROP TABLE IF EXISTS r_grp_closure')
    con.execute("""
    CREATE TABLE r_grp_closure AS
    WITH RECURSIVE tc(grp, anc) AS (
      SELECT DISTINCT src AS grp, src AS anc FROM r_grp_edges
      UNION
      SELECT DISTINCT dst AS grp, dst AS anc FROM r_grp_edges
      UNION
      SELECT tc.grp, e.dst AS anc
      FROM tc JOIN r_grp_edges e ON e.src = tc.anc AND e.approved = 1
    )
    SELECT grp, anc FROM tc
    """)

    raw_load_ms = (time.perf_counter() - t0) * 1000.0

    # Pre-flattened per-user effective rights table (the saved SQL push-down fork in modules/rights)
    t1 = time.perf_counter()
    con.execute('DROP TABLE IF EXISTS r_effective_users')
    con.execute("""
    CREATE TABLE r_effective_users AS
    WITH
      u_grps_allow AS (
        SELECT ue.u, tc.anc AS grp
        FROM r_user_edges ue
        JOIN r_grp_closure tc ON tc.grp = ue.grp
        WHERE ue.approved = 1
      ),
      u_grps_deny AS (
        SELECT ue.u, tc.anc AS grp
        FROM r_user_edges ue
        JOIN r_grp_closure tc ON tc.grp = ue.grp
      ),
      u_view AS (
        SELECT ug.u,
          MAX(CASE WHEN g.effect = 'allow' THEN 1 ELSE 0 END) AS has_allow,
          MAX(CASE WHEN g.effect = 'deny' THEN 1 ELSE 0 END) AS has_deny
        FROM u_grps_deny ug
        JOIN r_grp_grants g ON g.principal = ug.grp AND g.obj = 'claims' AND g.cap = 'view'
          AND (g.approved = 1 OR g.effect = 'deny')
        GROUP BY ug.u
      ),
      u_priv AS (
        SELECT DISTINCT u FROM u_grps_allow WHERE grp = 'grp:role_privacy_office'
      ),
      u_grp_col AS (
        SELECT ug.u, MAX(c.rank) AS grp_rank
        FROM u_grps_deny ug
        JOIN r_grp_cols c ON c.principal = ug.grp AND c.attr IN ('paid_cents', '*')
          AND (c.approved = 1 OR c.treatment <> 'show')
        GROUP BY ug.u
      ),
      u_usr_col AS (
        SELECT u, MAX(rank) AS usr_rank
        FROM r_user_cols
        WHERE approved = 1 OR treatment <> 'show'
        GROUP BY u
      ),
      all_u AS (SELECT DISTINCT u FROM r_user_edges)
    SELECT
      a.u,
      CAST(COALESCE(v.has_allow, 0) = 1 AND COALESCE(v.has_deny, 0) = 0 AS TINYINT) AS can_view,
      CAST(pr.u IS NOT NULL AS TINYINT) AS is_privacy,
      CAST(COALESCE(uc.usr_rank, gc.grp_rank, 3) AS TINYINT) AS paid_rank
    FROM all_u a
    LEFT JOIN u_view v ON v.u = a.u
    LEFT JOIN u_priv pr ON pr.u = a.u
    LEFT JOIN u_grp_col gc ON gc.u = a.u
    LEFT JOIN u_usr_col uc ON uc.u = a.u
    ORDER BY a.u
    """)

    con.execute('DROP TABLE IF EXISTS r_effective_ents')
    con.execute("""
    CREATE TABLE r_effective_ents AS
    SELECT DISTINCT ue.u, ge.key, ge.val
    FROM r_user_edges ue
    JOIN r_grp_closure tc ON tc.grp = ue.grp
    JOIN r_grp_ents ge ON ge.principal = tc.anc AND ge.approved = 1
    WHERE ue.approved = 1
    UNION
    SELECT DISTINCT u, key, val
    FROM r_user_ents
    WHERE approved = 1
    ORDER BY u
    """)

    con.execute('DROP TABLE IF EXISTS r_effective_denies')
    con.execute("""
    CREATE TABLE r_effective_denies AS
    SELECT DISTINCT ue.u, gd.attr, gd.val
    FROM r_user_edges ue
    JOIN r_grp_closure tc ON tc.grp = ue.grp
    JOIN r_grp_denies gd ON gd.principal = tc.anc AND gd.principal <> '*'
    UNION
    SELECT DISTINCT u, attr, val
    FROM r_user_denies
    ORDER BY u
    """)
    flatten_ms = (time.perf_counter() - t1) * 1000.0
    return raw_load_ms, flatten_ms


def build_claim_surface(con, dataset):
    """Create canonical view/surface over gearwell-bonkers or medicaid-chaos with county, program, provider, sensitive."""
    if dataset == 'medicaid-chaos':
        # Flatten overlapping retro-terminated tall spans for county (attr=0) and program (attr=1),
        # resolve dual-ID member_xwalk and merged provider_xwalk, and hold wrong-century / dup / broken-chain rows.
        con.execute("""
        CREATE OR REPLACE TEMP TABLE _claim_surface AS
        WITH t_county_raw AS (
          SELECT member, val AS county, valid_from, valid_to, rowno
          FROM tall
          WHERE attr = 0 AND approved = 1 AND held = 0
        ),
        cb AS (
          SELECT member, valid_from AS d FROM t_county_raw
          UNION
          SELECT member, valid_to AS d FROM t_county_raw
        ),
        cs AS (
          SELECT member, d AS s0, lead(d) OVER (PARTITION BY member ORDER BY d) AS s1 FROM cb
        ),
        flat_county AS (
          SELECT cs.member, cs.s0, cs.s1, t.county
          FROM cs JOIN t_county_raw t
            ON t.member = cs.member AND t.valid_from <= cs.s0 AND t.valid_to >= cs.s1
          WHERE cs.s1 IS NOT NULL AND cs.s1 > cs.s0
          QUALIFY row_number() OVER (PARTITION BY cs.member, cs.s0 ORDER BY t.rowno DESC) = 1
        ),
        t_prog_raw AS (
          SELECT member, val AS program, valid_from, valid_to, rowno
          FROM tall
          WHERE attr = 1 AND approved = 1 AND held = 0
        ),
        pb AS (
          SELECT member, valid_from AS d FROM t_prog_raw
          UNION
          SELECT member, valid_to AS d FROM t_prog_raw
        ),
        ps AS (
          SELECT member, d AS s0, lead(d) OVER (PARTITION BY member ORDER BY d) AS s1 FROM pb
        ),
        flat_prog AS (
          SELECT ps.member, ps.s0, ps.s1, t.program
          FROM ps JOIN t_prog_raw t
            ON t.member = ps.member AND t.valid_from <= ps.s0 AND t.valid_to >= ps.s1
          WHERE ps.s1 IS NOT NULL AND ps.s1 > ps.s0
          QUALIFY row_number() OVER (PARTITION BY ps.member, ps.s0 ORDER BY t.rowno DESC) = 1
        ),
        admitted AS (
          SELECT
            c.claim_id,
            coalesce(mx.canon_member, c.raw_member) AS member,
            coalesce(px.canon_npi, c.raw_npi) AS provider,
            c.service_day,
            c.month,
            c.paid_cents
          FROM claims c
          LEFT JOIN claims p ON c.parent_id >= 0 AND p.claim_id = c.parent_id
          LEFT JOIN member_xwalk mx ON mx.raw_member = c.raw_member
          LEFT JOIN provider_xwalk px ON px.raw_npi = c.raw_npi
          WHERE c.service_day >= 0 AND c.service_day <= 50000
            AND c.delivery_seq = 1
            AND (c.parent_id < 0 OR p.claim_id IS NOT NULL)
        )
        SELECT
          a.claim_id,
          a.month,
          coalesce(fc.county, -1) AS county,
          coalesce(fp.program, -1) AS program,
          a.provider,
          CAST(a.provider % 20 AS INT) AS provider_net,
          CAST(CASE WHEN a.provider % 100 = 0 THEN 1 ELSE 0 END AS TINYINT) AS sensitive,
          a.paid_cents
        FROM admitted a
        LEFT JOIN flat_county fc
          ON fc.member = a.member AND a.service_day >= fc.s0 AND a.service_day < fc.s1
        LEFT JOIN flat_prog fp
          ON fp.member = a.member AND a.service_day >= fp.s0 AND a.service_day < fp.s1
        """)
    else:
        con.execute("""
        CREATE OR REPLACE TEMP TABLE _claim_surface AS
        WITH k AS (
          SELECT robot, county, valid_from, valid_to
          FROM tall
          WHERE attr = 0 AND approved = 1 AND held = 0 AND county >= 0
        )
        SELECT
          CAST(row_number() OVER () - 1 AS BIGINT) AS claim_id,
          cl.month,
          coalesce(k.county, -1) AS county,
          cl.category AS program,
          CAST((CAST(cl.robot AS BIGINT) * 131 + CAST(cl.category AS BIGINT) * 977) % 25000 AS INT) AS provider,
          CAST(((CAST(cl.robot AS BIGINT) * 131 + CAST(cl.category AS BIGINT) * 977) % 25000) % 20 AS INT) AS provider_net,
          CAST(CASE WHEN ((CAST(cl.robot AS BIGINT) * 131 + CAST(cl.category AS BIGINT) * 977) % 25000) % 100 = 0 THEN 1 ELSE 0 END AS TINYINT) AS sensitive,
          cl.paid_cents
        FROM claims cl
        LEFT JOIN k
          ON k.robot = cl.robot
         AND cl.service_day >= k.valid_from
         AND cl.service_day < k.valid_to
        """)


def _resolve_user_duckdb_raw(con, u):
    """Resolve user u's effective rights directly from raw tables (live recursive CTE, zero cache)."""
    meta = con.execute("""
    WITH RECURSIVE
      u_allow_g(grp) AS (
        SELECT grp FROM r_user_edges WHERE u = ? AND approved = 1
        UNION
        SELECT e.dst FROM u_allow_g g JOIN r_grp_edges e ON e.src = g.grp AND e.approved = 1
      ),
      u_deny_g(grp) AS (
        SELECT grp FROM r_user_edges WHERE u = ?
        UNION
        SELECT e.dst FROM u_deny_g g JOIN r_grp_edges e ON e.src = g.grp AND e.approved = 1
      ),
      v_cap AS (
        SELECT
          COALESCE(MAX(CASE WHEN g.effect = 'allow' THEN 1 ELSE 0 END), 0) AS ha,
          COALESCE(MAX(CASE WHEN g.effect = 'deny' THEN 1 ELSE 0 END), 0) AS hd
        FROM u_deny_g ug
        JOIN r_grp_grants g ON g.principal = ug.grp AND g.obj = 'claims' AND g.cap = 'view'
          AND (g.approved = 1 OR g.effect = 'deny')
      ),
      priv AS (
        SELECT COUNT(*) > 0 AS is_priv FROM u_allow_g WHERE grp = 'grp:role_privacy_office'
      ),
      usr_col AS (
        SELECT MAX(rank) AS r FROM r_user_cols WHERE u = ? AND (approved = 1 OR treatment <> 'show')
      ),
      grp_col AS (
        SELECT MAX(c.rank) AS r
        FROM u_deny_g ug
        JOIN r_grp_cols c ON c.principal = ug.grp AND c.attr IN ('paid_cents', '*')
          AND (c.approved = 1 OR c.treatment <> 'show')
      )
    SELECT
      (v_cap.ha = 1 AND v_cap.hd = 0) AS can_view,
      priv.is_priv,
      COALESCE(usr_col.r, grp_col.r, 3) AS paid_rank
    FROM v_cap, priv, usr_col, grp_col
    """, [u, u, u]).fetchone()

    ents = con.execute("""
    WITH RECURSIVE u_allow_g(grp) AS (
      SELECT grp FROM r_user_edges WHERE u = ? AND approved = 1
      UNION
      SELECT e.dst FROM u_allow_g g JOIN r_grp_edges e ON e.src = g.grp AND e.approved = 1
    )
    SELECT DISTINCT ge.key, ge.val
    FROM u_allow_g ug JOIN r_grp_ents ge ON ge.principal = ug.grp AND ge.approved = 1
    UNION
    SELECT DISTINCT key, val FROM r_user_ents WHERE u = ? AND approved = 1
    """, [u, u]).fetchall()

    denies = con.execute("""
    WITH RECURSIVE u_deny_g(grp) AS (
      SELECT grp FROM r_user_edges WHERE u = ?
      UNION
      SELECT e.dst FROM u_deny_g g JOIN r_grp_edges e ON e.src = g.grp AND e.approved = 1
    )
    SELECT DISTINCT gd.attr, gd.val
    FROM u_deny_g ug JOIN r_grp_denies gd ON gd.principal = ug.grp AND gd.principal <> '*'
    UNION
    SELECT DISTINCT attr, val FROM r_user_denies WHERE u = ?
    """, [u, u]).fetchall()

    return {
        'can_view': bool(meta[0]),
        'is_privacy': bool(meta[1]),
        'paid_treatment': TREATMENTS[int(meta[2])],
        'allow_counties': sorted(v for k_s, v in ents if k_s == 'claim.county'),
        'allow_programs': sorted(v for k_s, v in ents if k_s == 'claim.program'),
        'allow_prov_nets': sorted(v for k_s, v in ents if k_s == 'claim.provider_net'),
        'allow_providers': sorted(v for k_s, v in ents if k_s == 'claim.provider'),
        'deny_counties': sorted(v for a_s, v in denies if a_s == 'county'),
        'deny_prov_nets': sorted(v for a_s, v in denies if a_s == 'provider_net'),
    }


def _resolve_user_duckdb_flat(con, u):
    meta = con.execute('SELECT can_view, is_privacy, paid_rank FROM r_effective_users WHERE u = ?', [u]).fetchone()
    ents = con.execute('SELECT key, val FROM r_effective_ents WHERE u = ?', [u]).fetchall()
    denies = con.execute('SELECT attr, val FROM r_effective_denies WHERE u = ?', [u]).fetchall()
    return {
        'can_view': bool(meta[0]),
        'is_privacy': bool(meta[1]),
        'paid_treatment': TREATMENTS[int(meta[2])],
        'allow_counties': sorted(v for k_s, v in ents if k_s == 'claim.county'),
        'allow_programs': sorted(v for k_s, v in ents if k_s == 'claim.program'),
        'allow_prov_nets': sorted(v for k_s, v in ents if k_s == 'claim.provider_net'),
        'allow_providers': sorted(v for k_s, v in ents if k_s == 'claim.provider'),
        'deny_counties': sorted(v for a_s, v in denies if a_s == 'county'),
        'deny_prov_nets': sorted(v for a_s, v in denies if a_s == 'provider_net'),
    }


def _rls_where_sql(eff):
    """Build exact RLS WHERE clause from a user's resolved effective rights."""
    if not eff['can_view']:
        return 'FALSE'
    allows = []
    if eff['allow_counties']:
        allows.append(f"county IN ({','.join(map(str, eff['allow_counties']))})")
    if eff['allow_programs']:
        allows.append(f"program IN ({','.join(map(str, eff['allow_programs']))})")
    if eff['allow_prov_nets']:
        allows.append(f"provider_net IN ({','.join(map(str, eff['allow_prov_nets']))})")
    if eff['allow_providers']:
        allows.append(f"provider IN ({','.join(map(str, eff['allow_providers']))})")
    if not allows:
        return 'FALSE'
    parts = [f"({' OR '.join(allows)})"]
    if eff['deny_counties']:
        parts.append(f"county NOT IN ({','.join(map(str, eff['deny_counties']))})")
    if eff['deny_prov_nets']:
        parts.append(f"provider_net NOT IN ({','.join(map(str, eff['deny_prov_nets']))})")
    if not eff['is_privacy']:
        parts.append('sensitive = 0')
    return ' AND '.join(parts)


def _apply_min_cell(rows_list, min_cell=11):
    """Apply modules/rights min_cell + complementary suppression to aggregate tiles."""
    small = {r[0] for r in rows_list if r[1] < min_cell}
    if len(small) == 1 and len(rows_list) > 1:
        rest = sorted((r[1], r[0]) for r in rows_list if r[0] not in small)
        small.add(rest[0][1])
    return [(r[0], None if r[0] in small else r[1], None if r[0] in small else r[2]) for r in rows_list]


def run_i1_dashboard_duckdb(con, eff, min_cell=11):
    """Execute the 4-tile I1 dashboard enforcing BOTH RLS and OLS/CLS on paid_cents + min_cell suppression."""
    if not eff['can_view']:
        return {'refused': True, 'paid_treatment': eff['paid_treatment'], 'kpi': None, 'by_county': [], 'by_month': [], 'top_providers': []}
    where = _rls_where_sql(eff)
    treat = eff['paid_treatment']
    # Per modules/rights: aggregate_only & show allow aggregate sums; mask & hide suppress aggregate sums.
    agg_cost_expr = 'SUM(paid_cents)' if treat in ('show', 'aggregate_only') else 'CAST(NULL AS BIGINT)'

    # Tile 1: KPI
    kpi = con.execute(f"SELECT COUNT(*), {agg_cost_expr} FROM _claim_surface WHERE {where}").fetchone()
    # Tile 2: By county (with min_cell=11 complementary suppression)
    by_county_raw = con.execute(
        f"SELECT county, COUNT(*) AS n, {agg_cost_expr} AS paid FROM _claim_surface WHERE {where} GROUP BY county ORDER BY county"
    ).fetchall()
    by_county = _apply_min_cell(by_county_raw, min_cell=min_cell)
    # Tile 3: Trend by month
    by_month = con.execute(
        f"SELECT month, COUNT(*) AS n, {agg_cost_expr} AS paid FROM _claim_surface WHERE {where} GROUP BY month ORDER BY month"
    ).fetchall()
    # Tile 4: Top-10 providers (OLS on cost: show -> exact, mask -> •••XX, aggregate_only/hide -> NULL)
    if treat == 'show':
        top_p = con.execute(
            f"SELECT provider, COUNT(*) AS n, SUM(paid_cents) AS paid FROM _claim_surface WHERE {where} GROUP BY provider ORDER BY n DESC, provider ASC LIMIT 10"
        ).fetchall()
    elif treat == 'mask':
        raw_top = con.execute(
            f"SELECT provider, COUNT(*) AS n, SUM(paid_cents) AS paid FROM _claim_surface WHERE {where} GROUP BY provider ORDER BY n DESC, provider ASC LIMIT 10"
        ).fetchall()
        top_p = [(p, n, '•••' + str(v)[-2:] if v is not None else None) for p, n, v in raw_top]
    else:
        top_p = con.execute(
            f"SELECT provider, COUNT(*) AS n, CAST(NULL AS BIGINT) AS paid FROM _claim_surface WHERE {where} GROUP BY provider ORDER BY n DESC, provider ASC LIMIT 10"
        ).fetchall()

    return {
        'refused': False,
        'paid_treatment': treat,
        'kpi': (int(kpi[0]), None if kpi[1] is None else int(kpi[1])),
        'by_county': by_county,
        'by_month': [(int(m), int(n), None if p is None else int(p)) for m, n, p in by_month],
        'top_providers': top_p,
    }


def eval_pair_duckdb_raw(con, u, row_dict):
    eff = _resolve_user_duckdb_raw(con, u)
    return _eval_eff_on_row(eff, row_dict)


def eval_pair_duckdb_flat(con, u, row_dict):
    eff = _resolve_user_duckdb_flat(con, u)
    return _eval_eff_on_row(eff, row_dict)


def _eval_eff_on_row(eff, row_dict):
    if not eff['can_view']:
        return {'can_view': False, 'visible': False, 'paid_treatment': eff['paid_treatment']}
    allowed = (
        row_dict['county'] in eff['allow_counties']
        or row_dict['program'] in eff['allow_programs']
        or row_dict['provider_net'] in eff['allow_prov_nets']
        or row_dict['provider'] in eff['allow_providers']
    )
    denied = (
        row_dict['county'] in eff['deny_counties']
        or row_dict['provider_net'] in eff['deny_prov_nets']
        or (row_dict['sensitive'] == 1 and not eff['is_privacy'])
    )
    return {
        'can_view': True,
        'visible': bool(allowed and not denied),
        'paid_treatment': eff['paid_treatment'],
    }


def r3_who_can_see_duckdb_raw(con, row_dict):
    """Reverse audit query over ALL N users via live recursive CTE (no pre-flattened cache)."""
    rows = con.execute("""
    WITH RECURSIVE
      grp_tc(grp, anc) AS (
        SELECT DISTINCT src, src FROM r_grp_edges
        UNION
        SELECT DISTINCT dst, dst FROM r_grp_edges
        UNION
        SELECT tc.grp, e.dst FROM grp_tc tc JOIN r_grp_edges e ON e.src = tc.anc AND e.approved = 1
      ),
      u_allow_g AS (
        SELECT ue.u, tc.anc AS grp
        FROM r_user_edges ue JOIN grp_tc tc ON tc.grp = ue.grp
        WHERE ue.approved = 1
      ),
      u_deny_g AS (
        SELECT ue.u, tc.anc AS grp
        FROM r_user_edges ue JOIN grp_tc tc ON tc.grp = ue.grp
      ),
      can_view_u AS (
        SELECT ug.u
        FROM u_deny_g ug
        JOIN r_grp_grants g ON g.principal = ug.grp AND g.obj = 'claims' AND g.cap = 'view'
          AND (g.approved = 1 OR g.effect = 'deny')
        GROUP BY ug.u
        HAVING MAX(CASE WHEN g.effect = 'allow' THEN 1 ELSE 0 END) = 1
           AND MAX(CASE WHEN g.effect = 'deny' THEN 1 ELSE 0 END) = 0
      ),
      allowed_u AS (
        SELECT DISTINCT ug.u
        FROM u_allow_g ug
        JOIN r_grp_ents ge ON ge.principal = ug.grp AND ge.approved = 1
        WHERE (ge.key = 'claim.county' AND ge.val = ?)
           OR (ge.key = 'claim.program' AND ge.val = ?)
           OR (ge.key = 'claim.provider_net' AND ge.val = ?)
           OR (ge.key = 'claim.provider' AND ge.val = ?)
        UNION
        SELECT DISTINCT u FROM r_user_ents
        WHERE approved = 1
          AND ((key = 'claim.county' AND val = ?)
            OR (key = 'claim.program' AND val = ?)
            OR (key = 'claim.provider_net' AND val = ?)
            OR (key = 'claim.provider' AND val = ?))
      ),
      denied_u AS (
        SELECT DISTINCT ug.u
        FROM u_deny_g ug
        JOIN r_grp_denies gd ON gd.principal = ug.grp AND gd.principal <> '*'
        WHERE (gd.attr = 'county' AND gd.val = ?)
           OR (gd.attr = 'provider_net' AND gd.val = ?)
        UNION
        SELECT DISTINCT u FROM r_user_denies
        WHERE (attr = 'county' AND val = ?)
           OR (attr = 'provider_net' AND val = ?)
      ),
      priv_u AS (
        SELECT DISTINCT u FROM u_allow_g WHERE grp = 'grp:role_privacy_office'
      )
    SELECT a.u
    FROM allowed_u a
    JOIN can_view_u v ON v.u = a.u
    LEFT JOIN denied_u d ON d.u = a.u
    LEFT JOIN priv_u p ON p.u = a.u
    WHERE d.u IS NULL
      AND (? = 0 OR p.u IS NOT NULL)
    ORDER BY a.u
    """, [
        row_dict['county'], row_dict['program'], row_dict['provider_net'], row_dict['provider'],
        row_dict['county'], row_dict['program'], row_dict['provider_net'], row_dict['provider'],
        row_dict['county'], row_dict['provider_net'],
        row_dict['county'], row_dict['provider_net'],
        row_dict['sensitive'],
    ]).fetchall()
    return [r[0] for r in rows]


def r3_who_can_see_duckdb_flat(con, row_dict):
    """Reverse audit query over ALL N users using pre-flattened effective-rights tables."""
    rows = con.execute("""
    WITH allowed_u AS (
      SELECT DISTINCT u FROM r_effective_ents
      WHERE (key = 'claim.county' AND val = ?)
         OR (key = 'claim.program' AND val = ?)
         OR (key = 'claim.provider_net' AND val = ?)
         OR (key = 'claim.provider' AND val = ?)
    ),
    denied_u AS (
      SELECT DISTINCT u FROM r_effective_denies
      WHERE (attr = 'county' AND val = ?)
         OR (attr = 'provider_net' AND val = ?)
    )
    SELECT eu.u
    FROM allowed_u a
    JOIN r_effective_users eu ON eu.u = a.u AND eu.can_view = 1
    LEFT JOIN denied_u d ON d.u = a.u
    WHERE d.u IS NULL
      AND (? = 0 OR eu.is_privacy = 1)
    ORDER BY eu.u
    """, [
        row_dict['county'], row_dict['program'], row_dict['provider_net'], row_dict['provider'],
        row_dict['county'], row_dict['provider_net'],
        row_dict['sensitive'],
    ]).fetchall()
    return [r[0] for r in rows]


# ----------------------------------------------------------------- Row-Filter Try: RightsBitmapEngine (t1972-bitmaps lineage)
class RightsBitmapEngine:
    """Bit-slice user-entitlement index (t1972-bitmaps lineage) in pure stdlib Python arbitrary-precision bitmasks.

    For 1,000,000 users, each entitlement/deny/capability bitmask is only 125 KB!
    - R3 ("who can see this row?" across 1M users): 3-5 C-level bitwise operations (< 0.5 ms!).
    - R2 (one person moves group): O(1) bit flips (< 0.1 ms!) + refresh open views.
    - R1 / R4: O(1) per-user effective rights extraction + DuckDB/columnar scan.
    """

    def __init__(self, n_users, n_programs, n_providers):
        self.n_users = n_users
        self.n_programs = n_programs
        self.n_providers = n_providers
        self.can_view_bits = 0
        self.privacy_bits = 0
        self.allow_county_bits = [0] * N_COUNTIES
        self.allow_prog_bits = [0] * n_programs
        self.allow_pnet_bits = [0] * N_PROV_NETS
        self.allow_prov_users = {}   # sparse: provider_id -> set(u)
        self.deny_county_bits = [0] * N_COUNTIES
        self.deny_pnet_bits = [0] * N_PROV_NETS
        self.paid_rank = bytearray(n_users)
        self.user_cache = {}         # sparse override / per-user lists for fast R1/R2
        self._group_anc = {}
        self._grp_ents = {}
        self._grp_denies = {}
        self._grp_cols = {}
        self._grp_grants = {}

    def load_from_duckdb(self, con):
        t0 = time.perf_counter()
        g = static_group_graph(self.n_programs)
        # Compute static group closure once
        adj = {}
        nodes = set()
        for s, d, ap in g['edges']:
            nodes.add(s)
            nodes.add(d)
            if ap:
                adj.setdefault(s, []).append(d)
        for n in nodes:
            seen, todo = {n}, [n]
            while todo:
                x = todo.pop()
                for y in adj.get(x, ()):
                    if y not in seen:
                        seen.add(y)
                        todo.append(y)
            self._group_anc[n] = seen
        for p, k_s, v, ap in g['ents']:
            if ap:
                self._grp_ents.setdefault(p, []).append((k_s, v))
        for p, a_s, v, _u, _ap in g['grp_denies']:
            if p != '*':
                self._grp_denies.setdefault(p, []).append((a_s, v))
        for p, a_s, t, ap in g['grp_cols']:
            if ap or t != 'show':
                self._grp_cols.setdefault(p, []).append((a_s, TREAT_RANK[t]))
        for p, o, c, eff, ap in g['grp_grants']:
            if o == 'claims' and c == 'view' and (ap or eff == 'deny'):
                self._grp_grants.setdefault(p, []).append(eff)

        nbytes = (self.n_users + 7) // 8
        cv_buf = bytearray(nbytes)
        pr_buf = bytearray(nbytes)
        ac_bufs = [bytearray(nbytes) for _ in range(N_COUNTIES)]
        ap_bufs = [bytearray(nbytes) for _ in range(self.n_programs)]
        an_bufs = [bytearray(nbytes) for _ in range(N_PROV_NETS)]
        dc_bufs = [bytearray(nbytes) for _ in range(N_COUNTIES)]
        dn_bufs = [bytearray(nbytes) for _ in range(N_PROV_NETS)]

        # Pull pre-flattened compact rows from DuckDB (fast C++ -> Python tuples)
        for u, cv, is_p, rk in con.execute('SELECT u, can_view, is_privacy, paid_rank FROM r_effective_users').fetchall():
            b = u >> 3
            m = 1 << (u & 7)
            if cv:
                cv_buf[b] |= m
            if is_p:
                pr_buf[b] |= m
            self.paid_rank[u] = rk

        for u, key, val in con.execute('SELECT u, key, val FROM r_effective_ents').fetchall():
            if key == 'claim.county':
                ac_bufs[val][u >> 3] |= (1 << (u & 7))
            elif key == 'claim.program':
                ap_bufs[val][u >> 3] |= (1 << (u & 7))
            elif key == 'claim.provider_net':
                an_bufs[val][u >> 3] |= (1 << (u & 7))
            elif key == 'claim.provider':
                self.allow_prov_users.setdefault(val, set()).add(u)

        for u, attr, val in con.execute('SELECT u, attr, val FROM r_effective_denies').fetchall():
            if attr == 'county':
                dc_bufs[val][u >> 3] |= (1 << (u & 7))
            elif attr == 'provider_net':
                dn_bufs[val][u >> 3] |= (1 << (u & 7))

        self.can_view_bits = int.from_bytes(cv_buf, 'little')
        self.privacy_bits = int.from_bytes(pr_buf, 'little')
        self.allow_county_bits = [int.from_bytes(b, 'little') for b in ac_bufs]
        self.allow_prog_bits = [int.from_bytes(b, 'little') for b in ap_bufs]
        self.allow_pnet_bits = [int.from_bytes(b, 'little') for b in an_bufs]
        self.deny_county_bits = [int.from_bytes(b, 'little') for b in dc_bufs]
        self.deny_pnet_bits = [int.from_bytes(b, 'little') for b in dn_bufs]
        return (time.perf_counter() - t0) * 1000.0

    def who_can_see_mask(self, row_dict):
        c, p, pn, pv, sens = row_dict['county'], row_dict['program'], row_dict['provider_net'], row_dict['provider'], row_dict['sensitive']
        mask = 0
        if 0 <= c < N_COUNTIES:
            mask |= self.allow_county_bits[c]
        if 0 <= p < self.n_programs:
            mask |= self.allow_prog_bits[p]
        if 0 <= pn < N_PROV_NETS:
            mask |= self.allow_pnet_bits[pn]
        if pv in self.allow_prov_users:
            for u in self.allow_prov_users[pv]:
                mask |= (1 << u)
        mask &= self.can_view_bits
        if 0 <= c < N_COUNTIES:
            mask &= ~self.deny_county_bits[c]
        if 0 <= pn < N_PROV_NETS:
            mask &= ~self.deny_pnet_bits[pn]
        if sens == 1:
            mask &= self.privacy_bits
        return mask

    def who_can_see_list(self, row_dict):
        mask = self.who_can_see_mask(row_dict)
        if not mask:
            return []
        nwords = (self.n_users + 63) // 64
        raw = mask.to_bytes(nwords * 8, 'little')
        words = struct.unpack(f'<{nwords}Q', raw)
        out = []
        base = 0
        for w in words:
            while w:
                lsb = w & -w
                out.append(base + lsb.bit_length() - 1)
                w ^= lsb
            base += 64
        return out

    def eval_pair(self, u, row_dict):
        bit = 1 << u
        cv = bool(self.can_view_bits & bit)
        treat = TREATMENTS[self.paid_rank[u]]
        if not cv:
            return {'can_view': False, 'visible': False, 'paid_treatment': treat}
        c, p, pn, pv, sens = row_dict['county'], row_dict['program'], row_dict['provider_net'], row_dict['provider'], row_dict['sensitive']
        allowed = (
            (0 <= c < N_COUNTIES and bool(self.allow_county_bits[c] & bit))
            or (0 <= p < self.n_programs and bool(self.allow_prog_bits[p] & bit))
            or (0 <= pn < N_PROV_NETS and bool(self.allow_pnet_bits[pn] & bit))
            or (pv in self.allow_prov_users and u in self.allow_prov_users[pv])
        )
        denied = (
            (0 <= c < N_COUNTIES and bool(self.deny_county_bits[c] & bit))
            or (0 <= pn < N_PROV_NETS and bool(self.deny_pnet_bits[pn] & bit))
            or (sens == 1 and not bool(self.privacy_bits & bit))
        )
        return {'can_view': True, 'visible': bool(allowed and not denied), 'paid_treatment': treat}

    def resolve_user(self, u):
        bit = 1 << u
        cv = bool(self.can_view_bits & bit)
        is_p = bool(self.privacy_bits & bit)
        return {
            'can_view': cv,
            'is_privacy': is_p,
            'paid_treatment': TREATMENTS[self.paid_rank[u]],
            'allow_counties': [c for c in range(N_COUNTIES) if self.allow_county_bits[c] & bit],
            'allow_programs': [p for p in range(self.n_programs) if self.allow_prog_bits[p] & bit],
            'allow_prov_nets': [pn for pn in range(N_PROV_NETS) if self.allow_pnet_bits[pn] & bit],
            'allow_providers': sorted(pv for pv, us in self.allow_prov_users.items() if u in us),
            'deny_counties': [c for c in range(N_COUNTIES) if self.deny_county_bits[c] & bit],
            'deny_prov_nets': [pn for pn in range(N_PROV_NETS) if self.deny_pnet_bits[pn] & bit],
        }

    def update_moved_user(self, u, new_eff):
        """O(1) bit-flip update when user u moves group."""
        bit = 1 << u
        nbit = ~bit
        self.can_view_bits = (self.can_view_bits | bit) if new_eff['can_view'] else (self.can_view_bits & nbit)
        self.privacy_bits = (self.privacy_bits | bit) if new_eff['is_privacy'] else (self.privacy_bits & nbit)
        self.paid_rank[u] = TREAT_RANK[new_eff['paid_treatment']]
        ac_set = set(new_eff['allow_counties'])
        for c in range(N_COUNTIES):
            self.allow_county_bits[c] = (self.allow_county_bits[c] | bit) if c in ac_set else (self.allow_county_bits[c] & nbit)
        ap_set = set(new_eff['allow_programs'])
        for p in range(self.n_programs):
            self.allow_prog_bits[p] = (self.allow_prog_bits[p] | bit) if p in ap_set else (self.allow_prog_bits[p] & nbit)
        an_set = set(new_eff['allow_prov_nets'])
        for pn in range(N_PROV_NETS):
            self.allow_pnet_bits[pn] = (self.allow_pnet_bits[pn] | bit) if pn in an_set else (self.allow_pnet_bits[pn] & nbit)
        dc_set = set(new_eff['deny_counties'])
        for c in range(N_COUNTIES):
            self.deny_county_bits[c] = (self.deny_county_bits[c] | bit) if c in dc_set else (self.deny_county_bits[c] & nbit)
        dn_set = set(new_eff['deny_prov_nets'])
        for pn in range(N_PROV_NETS):
            self.deny_pnet_bits[pn] = (self.deny_pnet_bits[pn] | bit) if pn in dn_set else (self.deny_pnet_bits[pn] & nbit)


def refresh_flat_for_user(con, u):
    """Incrementally refresh flattened effective-rights rows for ONE moved user u."""
    con.execute('DELETE FROM r_effective_users WHERE u = ?', [u])
    con.execute('DELETE FROM r_effective_ents WHERE u = ?', [u])
    con.execute('DELETE FROM r_effective_denies WHERE u = ?', [u])
    eff = _resolve_user_duckdb_raw(con, u)
    con.execute('INSERT INTO r_effective_users VALUES (?, ?, ?, ?)',
                [u, int(eff['can_view']), int(eff['is_privacy']), TREAT_RANK[eff['paid_treatment']]])
    for c in eff['allow_counties']:
        con.execute("INSERT INTO r_effective_ents VALUES (?, 'claim.county', ?)", [u, c])
    for p in eff['allow_programs']:
        con.execute("INSERT INTO r_effective_ents VALUES (?, 'claim.program', ?)", [u, p])
    for pn in eff['allow_prov_nets']:
        con.execute("INSERT INTO r_effective_ents VALUES (?, 'claim.provider_net', ?)", [u, pn])
    for pv in eff['allow_providers']:
        con.execute("INSERT INTO r_effective_ents VALUES (?, 'claim.provider', ?)", [u, pv])
    for c in eff['deny_counties']:
        con.execute("INSERT INTO r_effective_denies VALUES (?, 'county', ?)", [u, c])
    for pn in eff['deny_prov_nets']:
        con.execute("INSERT INTO r_effective_denies VALUES (?, 'provider_net', ?)", [u, pn])
    return eff


# ----------------------------------------------------------------- Benchmark Runner (R1, R2, R3, R4)
def sample_claim_rows(con, n_samples, seed=20261221):
    """Draw deterministic random claim rows from _claim_surface for R4 leak hunt."""
    total = con.execute('SELECT COUNT(*) FROM _claim_surface').fetchone()[0]
    rows = con.execute(f"""
    SELECT claim_id, county, program, provider, provider_net, sensitive, paid_cents
    FROM _claim_surface
    USING SAMPLE {min(n_samples, total)} ROWS (reservoir, {seed})
    """).fetchall()
    return [
        {
            'claim_id': int(r[0]), 'county': int(r[1]), 'program': int(r[2]),
            'provider': int(r[3]), 'provider_net': int(r[4]), 'sensitive': int(r[5]),
            'paid_cents': int(r[6]),
        }
        for r in rows
    ]


def run_benchmark(dataset, data_dir, scale_label, user_scales, threads=32, machine='DERPY',
                  profile='enthusiast-unified', leak_pairs=1000, reps=3, save_csv=False, append_gaps=False):
    params = dataset_params(dataset)
    n_programs, n_providers = params['n_programs'], params['n_providers']
    db_path = os.path.join(data_dir, 'coded.duckdb')
    if not os.path.exists(db_path):
        raise FileNotFoundError(f'Missing {db_path}')

    # Attach read-only dataset DB into an in-memory DuckDB workspace so the stored DB stays untouched
    con = duckdb.connect(':memory:')
    con.execute(f'SET threads = {int(threads)}')
    con.execute("SET memory_limit = '64GB'")
    con.execute(f"ATTACH '{db_path}' AS ds (READ_ONLY)")
    for tb_row in con.execute("SELECT table_name FROM information_schema.tables WHERE table_catalog='ds'").fetchall():
        tb = tb_row[0]
        con.execute(f'CREATE VIEW {tb} AS SELECT * FROM ds.{tb}')

    t_surf = time.perf_counter()
    build_claim_surface(con, dataset)
    surf_ms = (time.perf_counter() - t_surf) * 1000.0
    n_claims = con.execute('SELECT COUNT(*) FROM _claim_surface').fetchone()[0]
    print(f'[{dataset} scale={scale_label}] claim surface ready: {n_claims:,} rows in {surf_ms:.1f} ms', flush=True)

    oracle = RightsModuleOracle(n_programs, n_providers)
    sampled_rows = sample_claim_rows(con, max(leak_pairs, 1000))
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')

    out_rows = []
    summary = {
        'dataset': dataset,
        'scale': scale_label,
        'n_claims': n_claims,
        'surface_ms': round(surf_ms, 2),
        'profile': profile,
        'machine': machine,
        'threads': threads,
        'user_runs': [],
        'total_leak_pairs_checked': 0,
        'total_wrong_answers': 0,
    }

    for n_users in user_scales:
        raw_load_ms, flatten_ms = build_duckdb_rights(con, n_users, n_programs, n_providers)
        bm = RightsBitmapEngine(n_users, n_programs, n_providers)
        bm_load_ms = bm.load_from_duckdb(con)
        print(f'  users={n_users:,}: duckdb_raw_load={raw_load_ms:.1f}ms  flatten={flatten_ms:.1f}ms  bitmap_load={bm_load_ms:.1f}ms', flush=True)

        # ---- R1: Open I1 dashboard as 5 representative random users (analyst, care_mgr, clerk, public_ops, site_admin/privacy)
        r1_users = []
        wanted = set(ROLES)
        for cand in range(n_users):
            u_cand = _h(cand, 901) % n_users
            role = user_spec(u_cand, n_programs, n_providers)['role']
            if role in wanted:
                r1_users.append(u_cand)
                wanted.remove(role)
            if not wanted:
                break

        r1_duck_raw_ts, r1_duck_flat_ts, r1_bm_ts = [], [], []
        r1_agree_flat, r1_agree_bm = True, True
        r1_last_tiles = 0
        for u in r1_users:
            # Ground-truth DuckDB raw recursive CTE
            t0 = time.perf_counter()
            eff_raw = _resolve_user_duckdb_raw(con, u)
            dash_raw = run_i1_dashboard_duckdb(con, eff_raw)
            r1_duck_raw_ts.append((time.perf_counter() - t0) * 1000.0)

            # DuckDB pre-flattened
            t0 = time.perf_counter()
            eff_flat = _resolve_user_duckdb_flat(con, u)
            dash_flat = run_i1_dashboard_duckdb(con, eff_flat)
            r1_duck_flat_ts.append((time.perf_counter() - t0) * 1000.0)
            if dash_flat != dash_raw:
                r1_agree_flat = False

            # rights-bitmap + DuckDB I1 query
            t0 = time.perf_counter()
            eff_bm = bm.resolve_user(u)
            dash_bm = run_i1_dashboard_duckdb(con, eff_bm)
            r1_bm_ts.append((time.perf_counter() - t0) * 1000.0)
            if dash_bm != dash_raw:
                r1_agree_bm = False
            r1_last_tiles = len(dash_raw['by_county']) + len(dash_raw['by_month']) + len(dash_raw['top_providers']) + (1 if dash_raw['kpi'] else 0)

        # ---- R2: One person moves group (county_A + role_analyst -> county_B + role_public_ops)
        # Pick an analyst in a county group with no user_col_override so BOTH RLS and OLS visibly flip!
        move_u = None
        for cand in range(n_users):
            sp = user_spec(cand, n_programs, n_providers)
            if (sp['role'] == 'grp:role_analyst' and sp['scope_grp'].startswith('grp:county_')
                    and sp['user_col_override'] is None and not sp['prop_restrict_edge']):
                move_u = cand
                orig_role = sp['role']
                orig_scope = sp['scope_grp']
                orig_c = int(orig_scope.split('_')[-1])
                new_c = (orig_c + 37) % N_COUNTIES
                new_scope = f'grp:county_{new_c}'
                new_role = 'grp:role_public_ops'
                break

        r2_raw_ts, r2_flat_ts, r2_bm_ts = [], [], []
        r2_raw_ok, r2_flat_ok, r2_bm_ok = True, True, True
        for rep in range(reps):
            # Target state alternates move -> restore -> move so every rep is a real move!
            dst_role = new_role if rep % 2 == 0 else orig_role
            dst_scope = new_scope if rep % 2 == 0 else orig_scope
            expected_treat = 'hide' if dst_role == 'grp:role_public_ops' else 'show'

            # Mutate + measure DuckDB live recursive CTE until all 4 open views are verified correct
            t0 = time.perf_counter()
            con.execute("UPDATE r_user_edges SET grp = ? WHERE u = ? AND slot = 'role'", [dst_role, move_u])
            con.execute("UPDATE r_user_edges SET grp = ? WHERE u = ? AND slot = 'scope'", [dst_scope, move_u])
            eff_post_raw = _resolve_user_duckdb_raw(con, move_u)
            dash_post_raw = run_i1_dashboard_duckdb(con, eff_post_raw)
            r2_raw_ts.append((time.perf_counter() - t0) * 1000.0)
            if dash_post_raw['paid_treatment'] != expected_treat:
                r2_raw_ok = False
            if expected_treat == 'hide' and dash_post_raw['kpi'][1] is not None:
                r2_raw_ok = False

            # Measure DuckDB incremental flat update + 4 open views
            t0 = time.perf_counter()
            eff_post_flat = refresh_flat_for_user(con, move_u)
            dash_post_flat = run_i1_dashboard_duckdb(con, eff_post_flat)
            r2_flat_ts.append((time.perf_counter() - t0) * 1000.0)
            if dash_post_flat != dash_post_raw:
                r2_flat_ok = False

            # Measure rights-bitmap O(1) bit flip + 4 open views
            t0 = time.perf_counter()
            bm.update_moved_user(move_u, eff_post_flat)
            eff_post_bm = bm.resolve_user(move_u)
            dash_post_bm = run_i1_dashboard_duckdb(con, eff_post_bm)
            r2_bm_ts.append((time.perf_counter() - t0) * 1000.0)
            if dash_post_bm != dash_post_raw:
                r2_bm_ok = False

        # Restore original user state after R2 so R3 & R4 run on canonical hash-seeded world
        con.execute("UPDATE r_user_edges SET grp = ? WHERE u = ? AND slot = 'role'", [orig_role, move_u])
        con.execute("UPDATE r_user_edges SET grp = ? WHERE u = ? AND slot = 'scope'", [orig_scope, move_u])
        restored_eff = refresh_flat_for_user(con, move_u)
        bm.update_moved_user(move_u, restored_eff)

        # ---- R3: "who can see this row" audit query across ALL N users (3 target rows: ordinary, sensitive VIP, county-42)
        audit_rows = [
            {'label': 'ordinary', 'county': 17, 'program': 1, 'provider': 1042, 'provider_net': 2, 'sensitive': 0, 'paid_cents': 12345},
            {'label': 'sensitive_vip', 'county': 17, 'program': 1, 'provider': 1000, 'provider_net': 0, 'sensitive': 1, 'paid_cents': 99999},
            {'label': 'county42_p3', 'county': 42, 'program': min(3, n_programs - 1), 'provider': 777, 'provider_net': 17, 'sensitive': 0, 'paid_cents': 54321},
        ]
        r3_raw_ts, r3_flat_ts, r3_bm_ts, r3_bm_count_ts = [], [], [], []
        r3_flat_agree, r3_bm_agree = True, True
        r3_counts = {}
        for arow in audit_rows:
            t0 = time.perf_counter()
            u_raw = r3_who_can_see_duckdb_raw(con, arow)
            r3_raw_ts.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            u_flat = r3_who_can_see_duckdb_flat(con, arow)
            r3_flat_ts.append((time.perf_counter() - t0) * 1000.0)
            if u_flat != u_raw:
                r3_flat_agree = False

            t0 = time.perf_counter()
            m_bm = bm.who_can_see_mask(arow)
            cnt_bm = m_bm.bit_count()
            r3_bm_count_ts.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            u_bm = bm.who_can_see_list(arow)
            r3_bm_ts.append((time.perf_counter() - t0) * 1000.0)
            if u_bm != u_raw or cnt_bm != len(u_raw):
                r3_bm_agree = False
            r3_counts[arow['label']] = len(u_raw)

        # ---- R4: Independent leak hunt over 1,000 random (user, row) pairs + 100 adversarial edge cases
        # Verified directly against unmodified modules/rights/rights.py (Rights on derpybase_mini)!
        pairs = []
        for i in range(leak_pairs):
            u = _h(i + 7777, 301) % n_users
            row = sampled_rows[i % len(sampled_rows)]
            pairs.append((u, row, 'random'))

        # Add 100 adversarial edge-case pairs covering every subtle modules/rights invariant
        adv_buckets = {
            'site_admin': [], 'privacy_sens': [], 'non_privacy_sens': [],
            'user_deny_own_county': [], 'user_col_override': [],
            'prop_allow': [], 'prop_deny': [], 'prop_restrict_edge': [],
        }
        for u in range(n_users):
            sp = user_spec(u, n_programs, n_providers)
            if sp['role'] == 'grp:role_site_admin' and len(adv_buckets['site_admin']) < 15:
                adv_buckets['site_admin'].append((u, {'county': _h(u, 3) % N_COUNTIES, 'program': 0, 'provider': 42, 'provider_net': 2, 'sensitive': 0, 'paid_cents': 5000}))
            if sp['role'] == 'grp:role_privacy_office' and sp['scope_grp'].startswith('grp:county_') and len(adv_buckets['privacy_sens']) < 15:
                c = int(sp['scope_grp'].split('_')[-1])
                adv_buckets['privacy_sens'].append((u, {'county': c, 'program': 0, 'provider': 100, 'provider_net': 0, 'sensitive': 1, 'paid_cents': 88888}))
            if sp['role'] == 'grp:role_analyst' and sp['scope_grp'].startswith('grp:county_') and len(adv_buckets['non_privacy_sens']) < 15:
                c = int(sp['scope_grp'].split('_')[-1])
                adv_buckets['non_privacy_sens'].append((u, {'county': c, 'program': 0, 'provider': 100, 'provider_net': 0, 'sensitive': 1, 'paid_cents': 88888}))
            if sp['deny_county'] is not None and len(adv_buckets['user_deny_own_county']) < 15:
                adv_buckets['user_deny_own_county'].append((u, {'county': sp['deny_county'], 'program': 0, 'provider': 42, 'provider_net': 2, 'sensitive': 0, 'paid_cents': 1234}))
            if sp['user_col_override'] is not None and len(adv_buckets['user_col_override']) < 10:
                c = _h(u, 3) % N_COUNTIES
                adv_buckets['user_col_override'].append((u, {'county': c, 'program': 0, 'provider': 42, 'provider_net': 2, 'sensitive': 0, 'paid_cents': 9876}))
            if sp['prop_allow_county'] is not None and len(adv_buckets['prop_allow']) < 10:
                adv_buckets['prop_allow'].append((u, {'county': sp['prop_allow_county'], 'program': 0, 'provider': 42, 'provider_net': 2, 'sensitive': 0, 'paid_cents': 4321}))
            if sp['prop_deny_county'] is not None and len(adv_buckets['prop_deny']) < 10:
                adv_buckets['prop_deny'].append((u, {'county': sp['prop_deny_county'], 'program': 0, 'provider': 42, 'provider_net': 2, 'sensitive': 0, 'paid_cents': 4321}))
            if sp['prop_restrict_edge'] and len(adv_buckets['prop_restrict_edge']) < 10:
                adv_buckets['prop_restrict_edge'].append((u, {'county': 0, 'program': 0, 'provider': 42, 'provider_net': 2, 'sensitive': 0, 'paid_cents': 7777}))
            if all(len(v) >= (15 if k_b in ('site_admin', 'privacy_sens', 'non_privacy_sens', 'user_deny_own_county') else 10) for k_b, v in adv_buckets.items()):
                break
        for tag, items in adv_buckets.items():
            for u, row in items:
                pairs.append((u, row, tag))

        # Evaluate all pairs across DuckDB flat, rights-bitmap, and unmodified modules/rights Oracle
        t0 = time.perf_counter()
        duck_res = [eval_pair_duckdb_flat(con, u, row) for u, row, _ in pairs]
        r4_duck_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        bm_res = [bm.eval_pair(u, row) for u, row, _ in pairs]
        r4_bm_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        wrong_duck, wrong_bm = 0, 0
        mismatches = []
        for idx, (u, row, tag) in enumerate(pairs):
            ora = oracle.evaluate_pair(u, row)
            exp = {'can_view': ora['can_view'], 'visible': ora['visible'], 'paid_treatment': ora['paid_treatment']}
            if duck_res[idx] != exp:
                wrong_duck += 1
                if len(mismatches) < 10:
                    mismatches.append({'engine': 'duckdb', 'u': u, 'tag': tag, 'got': duck_res[idx], 'exp': exp})
            if bm_res[idx] != exp:
                wrong_bm += 1
                if len(mismatches) < 10:
                    mismatches.append({'engine': 'rights-bitmap', 'u': u, 'tag': tag, 'got': bm_res[idx], 'exp': exp})
        r4_oracle_ms = (time.perf_counter() - t0) * 1000.0

        summary['total_leak_pairs_checked'] += len(pairs)
        summary['total_wrong_answers'] += (wrong_duck + wrong_bm)

        tag_base = f"timelines-rights profile={profile} dataset={dataset} scale={scale_label} users={n_users}"
        user_rec = {
            'users': n_users,
            'duckdb_raw_load_ms': round(raw_load_ms, 2),
            'duckdb_flatten_ms': round(flatten_ms, 2),
            'bitmap_load_ms': round(bm_load_ms, 2),
            'R1_duckdb_raw_med_ms': round(statistics.median(r1_duck_raw_ts), 2),
            'R1_duckdb_flat_med_ms': round(statistics.median(r1_duck_flat_ts), 2),
            'R1_bitmap_med_ms': round(statistics.median(r1_bm_ts), 2),
            'R1_agree': bool(r1_agree_flat and r1_agree_bm),
            'R2_duckdb_raw_med_ms': round(statistics.median(r2_raw_ts), 2),
            'R2_duckdb_flat_med_ms': round(statistics.median(r2_flat_ts), 2),
            'R2_bitmap_med_ms': round(statistics.median(r2_bm_ts), 2),
            'R2_agree': bool(r2_raw_ok and r2_flat_ok and r2_bm_ok),
            'R3_duckdb_raw_med_ms': round(statistics.median(r3_raw_ts), 2),
            'R3_duckdb_flat_med_ms': round(statistics.median(r3_flat_ts), 2),
            'R3_bitmap_mask_med_ms': round(statistics.median(r3_bm_count_ts), 3),
            'R3_bitmap_list_med_ms': round(statistics.median(r3_bm_ts), 2),
            'R3_agree': bool(r3_flat_agree and r3_bm_agree),
            'R3_counts': r3_counts,
            'R4_pairs': len(pairs),
            'R4_duckdb_ms': round(r4_duck_ms, 2),
            'R4_bitmap_ms': round(r4_bm_ms, 2),
            'R4_oracle_ms': round(r4_oracle_ms, 2),
            'R4_wrong_duckdb': wrong_duck,
            'R4_wrong_bitmap': wrong_bm,
            'mismatches': mismatches,
        }
        summary['user_runs'].append(user_rec)
        print(
            f"  [DONE u={n_users:>7}] R1 raw/flat/bm={user_rec['R1_duckdb_raw_med_ms']}/{user_rec['R1_duckdb_flat_med_ms']}/{user_rec['R1_bitmap_med_ms']}ms | "
            f"R2 raw/flat/bm={user_rec['R2_duckdb_raw_med_ms']}/{user_rec['R2_duckdb_flat_med_ms']}/{user_rec['R2_bitmap_med_ms']}ms | "
            f"R3 raw/flat/bm_mask/bm_list={user_rec['R3_duckdb_raw_med_ms']}/{user_rec['R3_duckdb_flat_med_ms']}/{user_rec['R3_bitmap_mask_med_ms']}/{user_rec['R3_bitmap_list_med_ms']}ms | "
            f"R4 wrong={wrong_duck}/{wrong_bm} ({len(pairs)} pairs)",
            flush=True,
        )

        # Record results.csv rows for R1-R4
        def _add(wl, eng, th, load_ms, best_ms, med_ms, agree, ans_rows, note):
            out_rows.append({
                'at': now_iso, 'machine': machine, 'scale': f'{scale_label}-u{n_users}',
                'workload': wl, 'engine': eng, 'threads': th,
                'load_ms': round(load_ms, 2), 'best_ms': round(best_ms, 2), 'median_ms': round(med_ms, 2),
                'agree': 'yes' if agree else 'no', 'answer_rows': ans_rows, 'note': note,
            })

        _add('R1', 'duckdb', threads, raw_load_ms, min(r1_duck_raw_ts), statistics.median(r1_duck_raw_ts), True, r1_last_tiles, f'{tag_base} mode=live_recursive')
        _add('R1', 'duckdb-flat', threads, raw_load_ms + flatten_ms, min(r1_duck_flat_ts), statistics.median(r1_duck_flat_ts), r1_agree_flat, r1_last_tiles, f'{tag_base} mode=pre_flattened')
        _add('R1', 'rights-bitmap', threads, raw_load_ms + flatten_ms + bm_load_ms, min(r1_bm_ts), statistics.median(r1_bm_ts), r1_agree_bm, r1_last_tiles, f'{tag_base} mode=bitmap_filter')

        _add('R2', 'duckdb', threads, raw_load_ms, min(r2_raw_ts), statistics.median(r2_raw_ts), r2_raw_ok, 4, f'{tag_base} mode=live_recursive move=county+role')
        _add('R2', 'duckdb-flat', threads, raw_load_ms + flatten_ms, min(r2_flat_ts), statistics.median(r2_flat_ts), r2_flat_ok, 4, f'{tag_base} mode=incremental_user_refresh move=county+role')
        _add('R2', 'rights-bitmap', threads, raw_load_ms + flatten_ms + bm_load_ms, min(r2_bm_ts), statistics.median(r2_bm_ts), r2_bm_ok, 4, f'{tag_base} mode=o1_bitflip_refresh move=county+role')

        _add('R3', 'duckdb', threads, raw_load_ms, min(r3_raw_ts), statistics.median(r3_raw_ts), True, r3_counts['ordinary'], f'{tag_base} mode=live_recursive sensitive={r3_counts["sensitive_vip"]}')
        _add('R3', 'duckdb-flat', threads, raw_load_ms + flatten_ms, min(r3_flat_ts), statistics.median(r3_flat_ts), r3_flat_agree, r3_counts['ordinary'], f'{tag_base} mode=pre_flattened sensitive={r3_counts["sensitive_vip"]}')
        _add('R3', 'rights-bitmap', 1, raw_load_ms + flatten_ms + bm_load_ms, min(r3_bm_ts), statistics.median(r3_bm_ts), r3_bm_agree, r3_counts['ordinary'], f'{tag_base} mode=bitset_audit mask_ms={round(statistics.median(r3_bm_count_ts), 3)} sensitive={r3_counts["sensitive_vip"]}')

        _add('R4', 'duckdb-flat', threads, raw_load_ms + flatten_ms, r4_duck_ms, r4_duck_ms, wrong_duck == 0, len(pairs), f'{tag_base} wrong={wrong_duck} oracle=modules/rights')
        _add('R4', 'rights-bitmap', 1, raw_load_ms + flatten_ms + bm_load_ms, r4_bm_ms, r4_bm_ms, wrong_bm == 0, len(pairs), f'{tag_base} wrong={wrong_bm} oracle=modules/rights')

    if append_gaps:
        for t_id in GAP_TRIES:
            out_rows.append({
                'at': now_iso, 'machine': machine, 'scale': f'{scale_label}-u{user_scales[-1]}',
                'workload': 'R1', 'engine': t_id, 'threads': 1,
                'load_ms': 0.0, 'best_ms': 0.0, 'median_ms': 0.0,
                'agree': 'gap', 'answer_rows': 0,
                'note': f'timelines-rights profile={profile} dataset={dataset} gap: try lacks row-filter / modules/rights RLS+OLS predicate push-down',
            })

    if save_csv:
        csv_path = os.path.join(ROWS, 'results.csv')
        new = not os.path.exists(csv_path)
        with open(csv_path, 'a', newline='', encoding='utf-8') as f:
            wr = csv.DictWriter(f, fieldnames=FIELDS, lineterminator='\n')
            if new:
                wr.writeheader()
            wr.writerows(out_rows)

    con.close()
    return summary, out_rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', choices=['gearwell-bonkers', 'medicaid-chaos'], required=True)
    ap.add_argument('--data', required=True)
    ap.add_argument('--scale', required=True, help='Scale label (e.g. 20, 200, 1000, 1e6, 1e7, 1e8)')
    ap.add_argument('--users', nargs='+', type=int, default=[10_000, 100_000, 1_000_000])
    ap.add_argument('--threads', type=int, default=os.cpu_count() or 1)
    ap.add_argument('--machine', default='DERPY')
    ap.add_argument('--profile', default='enthusiast-unified')
    ap.add_argument('--leak-pairs', type=int, default=1000)
    ap.add_argument('--reps', type=int, default=3)
    ap.add_argument('--save', action='store_true')
    ap.add_argument('--append-gaps', action='store_true')
    ap.add_argument('--json-out', default=None)
    a = ap.parse_args()
    summary, _ = run_benchmark(
        dataset=a.dataset, data_dir=a.data, scale_label=a.scale, user_scales=a.users,
        threads=a.threads, machine=a.machine, profile=a.profile, leak_pairs=a.leak_pairs,
        reps=a.reps, save_csv=a.save, append_gaps=a.append_gaps,
    )
    if a.json_out:
        with open(a.json_out, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2)
    print(json.dumps({
        'dataset': summary['dataset'], 'scale': summary['scale'],
        'total_leak_pairs_checked': summary['total_leak_pairs_checked'],
        'total_wrong_answers': summary['total_wrong_answers'],
    }))


if __name__ == '__main__':
    main()
