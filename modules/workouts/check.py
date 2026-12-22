#!/usr/bin/env python3
"""Independent answers for the workouts, worked out in plain Python straight from the challenge files (no layer rows,
no kit). test_layer.js compares the layer's answers with these. Writes expected.json beside this file.

    python modules/workouts/check.py [--wow DIR]
"""
import argparse, collections, csv, datetime as dt, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import data_file, pinned_orders_2023, pinned_orders_products, superstore_xls


def w01(wow):
    s = collections.defaultdict(float)
    for r in csv.DictReader(open(data_file('2024/Superstore 2023.csv', wow), encoding='utf-8-sig')):
        d = dt.datetime.strptime(r['Order Date'][:10], '%d/%m/%Y')
        s[(r['State'], (d.year, (d.month - 1) // 3))] += float(r['Sales'])
    qs = sorted({k[1] for k in s}); out = {}
    for st in sorted({k[0] for k in s}):
        vals = {q: (v * 10 if v < 5000 else v) for (a, q), v in s.items() if a == st}
        thr = 2 * sum(vals.values()) / len(vals)
        above = [1 if q in vals and vals[q] > thr else 0 for q in qs]
        out[st] = {'threshold': round(thr, 2), 'above_count': sum(above), 'urgent': above[-1]}
    order = sorted(out, key=lambda k: (-out[k]['urgent'], -out[k]['above_count'], k))
    return {'states': out, 'order': order, 'filled': sum(1 for st in out for q in qs if (st, q) not in s)}


def w02(wow):
    cnt = collections.Counter()
    for r in csv.DictReader(open(data_file('2022/Hospital ER.csv', wow), encoding='utf-8-sig')):
        d = dt.datetime.strptime(r['date'], '%Y-%m-%d %H:%M:%S')
        if '%d Q%d' % (d.year, (d.month - 1) // 3 + 1) != '2020 Q4':
            continue
        start = d.hour * 60 + d.minute + d.second / 60
        end = start + int(r['patient_waittime'])
        t = math.floor(start / 30) * 30
        while t < end:
            cnt[int(t % 1440)] += 1
            t += 30
    return {'quarter': '2020 Q4', 'by_slot_minutes': {str(k): v for k, v in sorted(cnt.items())}, 'busiest': max(cnt.values())}


def hav(lon1, lat1, lon2, lat2):
    r = math.pi / 180
    a = math.sin((lat2 - lat1) * r / 2) ** 2 + math.cos(lat1 * r) * math.cos(lat2 * r) * math.sin((lon2 - lon1) * r / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(a))


def w03(wow):
    pumps = list(csv.DictReader(open(data_file('2021/water_pumps.csv', wow), encoding='utf-8-sig')))
    deaths = list(csv.DictReader(open(data_file('2021/deaths_individual.csv', wow), encoding='utf-8-sig')))
    by = collections.defaultdict(list)
    for d in deaths:
        best = min(pumps, key=lambda p: hav(float(d['DeathLon']), float(d['DeathLat']), float(p['PumpLon']), float(p['PumpLat'])))
        by[best['Location']].append(hav(float(d['DeathLon']), float(d['DeathLat']), float(best['PumpLon']), float(best['PumpLat'])))
    allv = [v for l in by.values() for v in l]
    return {'deaths_nearest': {k: len(v) for k, v in by.items()}, 'avg_dist': {k: round(sum(v) / len(v), 2) for k, v in by.items()},
            'avg_all': round(sum(allv) / len(allv), 2), 'within_100': sum(1 for v in allv if v <= 100)}


def w04(wow):
    per = collections.defaultdict(float)
    for r in superstore_xls(data_file('2023/Sample - Superstore.xls', wow)):
        per[(r['Sub-Category'], r['Product Name'])] += float(r['Sales'])
    out = {}
    for sub in sorted({k[0] for k in per}):
        vals = sorted((v for (s, p), v in per.items() if s == sub), reverse=True)
        out[sub] = {'sales': round(sum(vals), 2), 'top5': round(sum(vals[:5]), 2), 'share5': round(sum(vals[:5]) / sum(vals), 6)}
    return {'subs': out, 'order_share': sorted(out, key=lambda k: -out[k]['share5'])}


def _pareto_calc(items, target):
    ordered = sorted(items.items(), key=lambda kv: (-kv[1], kv[0]))
    total = sum(v for _, v in ordered)
    cum = 0.0
    cc = 0
    cross_prod = None
    cross_cum = None
    for idx, (k, v) in enumerate(ordered, 1):
        prev = cum / total if total > 0 else 0.0
        cum += v
        if total > 0 and prev < target:
            cc += 1
            cross_prod = k
            cross_cum = cum / total
    return {
        'n_products': len(ordered),
        'total_sales': round(total, 2),
        'top1_product': ordered[0][0],
        'top1_sales': round(ordered[0][1], 2),
        'cross_count': cc,
        'cross_share': round(cc / len(ordered), 6),
        'cross_product': cross_prod,
        'cross_cum_share': round(cross_cum, 6),
    }


def w13(wow):
    tables, _ = pinned_orders_products(wow)
    d = tables['orders']['data']
    all_p = collections.defaultdict(float)
    by_cat = collections.defaultdict(lambda: collections.defaultdict(float))
    for cat, prod, sales in zip(d['category'], d['product'], d['sales']):
        all_p[prod] += float(sales)
        by_cat[cat][prod] += float(sales)
    return {
        'all_80': _pareto_calc(all_p, 0.80),
        'all_50': _pareto_calc(all_p, 0.50),
        'all_90': _pareto_calc(all_p, 0.90),
        'by_category_80': {c: _pareto_calc(m, 0.80) for c, m in sorted(by_cat.items())},
    }


def _topn_calc(rows, n_keep, metric, pin='last'):
    sales = collections.defaultdict(float)
    cnt = collections.Counter()
    for st, sv in rows:
        sales[st] += sv
        cnt[st] += 1
    scores = {st: (sales[st] if metric == 'sales' else cnt[st] if metric == 'orders_n' else sales[st] / cnt[st]) for st in sales}
    ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    top_names = [k for k, _ in ranked[:n_keep]]
    rest_names = [k for k, _ in ranked[n_keep:]]
    total_sales = sum(sales.values())
    buckets = {}
    for st in top_names:
        buckets[st] = {'sales': round(sales[st], 2), 'orders_n': cnt[st], 'avg_order': round(sales[st] / cnt[st], 4),
                       'states_n': 1, 'share': round(sales[st] / total_sales, 6), 'is_other': False}
    if rest_names:
        rs = sum(sales[s] for s in rest_names)
        rc = sum(cnt[s] for s in rest_names)
        buckets['All Others'] = {'sales': round(rs, 2), 'orders_n': rc, 'avg_order': round(rs / rc, 4),
                                 'states_n': len(rest_names), 'share': round(rs / total_sales, 6), 'is_other': True}
    order = top_names + (['All Others'] if rest_names else [])
    if pin == 'first' and rest_names:
        order = ['All Others'] + top_names
    return {'order': order, 'buckets': buckets, 'other_count': len(rest_names), 'total_states': len(ranked)}


def w14(wow):
    tables, _ = pinned_orders_2023(wow)
    d = tables['orders']['data']
    all_rows = [(st, float(s)) for st, s in zip(d['state'], d['sales'])]
    rows_2023 = [(st, float(s)) for st, ms_v, s in zip(d['state'], d['order_date'], d['sales'])
                 if dt.datetime.fromtimestamp(ms_v / 1000, tz=dt.timezone.utc).year == 2023]
    return {
        'top5_sales_all': _topn_calc(all_rows, 5, 'sales', 'last'),
        'top8_sales_all': _topn_calc(all_rows, 8, 'sales', 'last'),
        'top5_avg_all': _topn_calc(all_rows, 5, 'avg_order', 'last'),
        'top5_sales_2023': _topn_calc(rows_2023, 5, 'sales', 'last'),
        'top5_sales_pin_first': _topn_calc(all_rows, 5, 'sales', 'first'),
    }


def _month_ms(ms_v):
    d = dt.datetime.fromtimestamp(ms_v / 1000, tz=dt.timezone.utc)
    return int(dt.datetime(d.year, d.month, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)


def _rolling_series(months, by_m, span, min_periods):
    out = {}
    for i, m in enumerate(months):
        lo = max(0, i - span + 1)
        vals = [by_m.get(months[j], 0.0) for j in range(lo, i + 1)]
        if len(vals) < min_periods:
            out[str(m)] = {'avg': None, 'sum': None}
        else:
            out[str(m)] = {'avg': round(sum(vals) / len(vals), 4), 'sum': round(sum(vals), 4)}
    return out


def w15(wow):
    tables, _ = pinned_orders_2023(wow)
    d = tables['orders']['data']
    all_m = collections.defaultdict(float)
    by_st = collections.defaultdict(lambda: collections.defaultdict(float))
    for st, ms_v, s in zip(d['state'], d['order_date'], d['sales']):
        mm = _month_ms(ms_v)
        all_m[mm] += float(s)
        by_st[st][mm] += float(s)
    months = sorted(all_m.keys())
    focus = {}
    for st in ('California', 'Alabama', 'Kansas'):
        focus[st] = {
            'gap_months': sum(1 for m in months if m not in by_st[st]),
            'roll6_full': _rolling_series(months, by_st[st], 6, 6),
            'roll6_partial': _rolling_series(months, by_st[st], 6, 1),
            'roll3_full': _rolling_series(months, by_st[st], 3, 3),
        }
    return {
        'n_months': len(months),
        'all_roll6_full': _rolling_series(months, all_m, 6, 6),
        'states': focus,
    }


def _quarter_ms(ms_v):
    d = dt.datetime.fromtimestamp(ms_v / 1000, tz=dt.timezone.utc)
    return int(dt.datetime(d.year, ((d.month - 1) // 3) * 3 + 1, 1, tzinfo=dt.timezone.utc).timestamp() * 1000)


def _q_diff(a_ms, b_ms):
    da = dt.datetime.fromtimestamp(a_ms / 1000, tz=dt.timezone.utc)
    db = dt.datetime.fromtimestamp(b_ms / 1000, tz=dt.timezone.utc)
    return (db.year - da.year) * 4 + ((db.month - 1) // 3 - (da.month - 1) // 3)


def w16(wow):
    tables, _ = pinned_orders_2023(wow)
    d = tables['orders']['data']
    q_by_st = collections.defaultdict(set)
    all_q = set()
    sales_by = collections.defaultdict(float)
    st_active = collections.defaultdict(set)
    for st, ms_v, s in zip(d['state'], d['order_date'], d['sales']):
        q = _quarter_ms(ms_v)
        q_by_st[st].add(q)
        all_q.add(q)
    cohort_of = {st: min(qs) for st, qs in q_by_st.items()}
    max_q = max(all_q)
    for st, ms_v, s in zip(d['state'], d['order_date'], d['sales']):
        q = _quarter_ms(ms_v)
        cq = cohort_of[st]
        age = _q_diff(cq, q)
        st_active[(cq, age)].add(st)
        sales_by[(cq, age)] += float(s)
    cohorts = sorted(set(cohort_of.values()))
    maturity = {str(cq): _q_diff(cq, max_q) for cq in cohorts}
    cells = {}
    observed_zeros = 0
    for cq in cohorts:
        csize = len(st_active[(cq, 0)])
        for age in range(0, maturity[str(cq)] + 1):
            act = len(st_active[(cq, age)])
            if act == 0:
                observed_zeros += 1
            cells[f'{cq}|{age}'] = {
                'active': act,
                'cohort_size': csize,
                'retention': round(act / csize, 6),
                'sales': round(sales_by[(cq, age)], 2),
                'filled': act == 0,
            }
    max_age = max(maturity.values())
    future_skipped = len(cohorts) * (max_age + 1) - len(cells)
    return {
        'cohorts': [str(c) for c in cohorts],
        'maturity': maturity,
        'observed_zeros': observed_zeros,
        'future_skipped': future_skipped,
        'total_observable_cells': len(cells),
        'cells': cells,
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--wow')
    ap.add_argument('--only-new', action='store_true', help='keep existing W01-W04 in expected.json and recompute W13-W16 offline')
    a = ap.parse_args()
    exp_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'expected.json')
    if a.only_new and os.path.exists(exp_path):
        exp = json.load(open(exp_path, encoding='utf-8'))
    else:
        exp = {'W01': w01(a.wow), 'W02': w02(a.wow), 'W03': w03(a.wow), 'W04': w04(a.wow)}
    exp['W13'] = w13(a.wow)
    exp['W14'] = w14(a.wow)
    exp['W15'] = w15(a.wow)
    exp['W16'] = w16(a.wow)
    with open(exp_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(exp, f, indent=1, sort_keys=True)
    print('W13 80%% cross:', exp['W13']['all_80']['cross_count'], '/', exp['W13']['all_80']['n_products'],
          '| W14 top5 other:', exp['W14']['top5_sales_all']['other_count'], 'sales', exp['W14']['top5_sales_all']['buckets']['All Others']['sales'],
          '| W15 AL/KS gaps:', exp['W15']['states']['Alabama']['gap_months'], '/', exp['W15']['states']['Kansas']['gap_months'],
          '| W16 cohorts:', len(exp['W16']['cohorts']), 'obsZeros:', exp['W16']['observed_zeros'], 'futureSkipped:', exp['W16']['future_skipped'])
