"""Write rows.json for the hybrids gallery from the model embedded in ../studio.html.

Rows: claim_event and claim_held at CUT-FINAL, voided chains dropped, amounts in dollars
(held rows carry their held source amount, flagged held=1, never counted as paid)."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

def main(out=HERE / 'rows.json'):
    s = (HERE.parent / 'studio.html').read_text()
    M = json.loads(re.search(r'<script[^>]*id="model"[^>]*>(.*?)</script>', s, re.S).group(1))
    ce, ch, months = M['facts']['claim_event']['CUT-FINAL'], M['facts']['claim_held']['CUT-FINAL'], M['months']
    keys = ['provider', 'practice', 'specialty', 'member_key', 'payer', 'dx', 'bill_kind']
    d = {k: [] for k in keys}
    def ix(k, v):
        if v not in d[k]:
            d[k].append(v)
        return d[k].index(v)
    rows, desc = [], {}
    for held, src in ((0, ce), (1, ch)):
        for r in src:
            if r.get('status') == 'void':
                continue
            desc[r['dx']] = r.get('dx_desc', '')
            amt = r.get('held_source_amount', 0) if held else (r.get('paid_usd') or 0)
            rows.append([ix('provider', r['provider']), ix('practice', r['practice']), ix('specialty', r['specialty']),
                         ix('member_key', r['member_key']), ix('payer', r['payer']), months.index(r['svc_month']),
                         int(r['svc'][8:10]), round(amt / 100), ix('dx', r['dx']), ix('bill_kind', r['bill_kind']), held])
    out_obj = {'months': months, 'dict': d, 'dxdesc': [desc[x] for x in d['dx']],
               'cols': ['provider', 'practice', 'specialty', 'member', 'payer', 'm', 'day', 'paid', 'dx', 'kind', 'held'],
               'rows': rows, 'source': 'claim_event + claim_held at CUT-FINAL (voids dropped)'}
    Path(out).write_text(json.dumps(out_obj, separators=(',', ':')))
    print(f'{len(rows)} rows -> {out}')

if __name__ == '__main__':
    main(*sys.argv[1:])
