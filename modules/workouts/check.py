#!/usr/bin/env python3
"""Independent answers for the workouts, worked out in plain Python straight from the challenge files (no layer rows,
no kit). test_layer.js compares the layer's answers with these. Writes expected.json beside this file.

    python modules/workouts/check.py [--wow DIR]
"""
import argparse, collections, csv, datetime as dt, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import data_file, superstore_xls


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


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--wow'); a = ap.parse_args()
    exp = {'W01': w01(a.wow), 'W02': w02(a.wow), 'W03': w03(a.wow), 'W04': w04(a.wow)}
    json.dump(exp, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'expected.json'), 'w'), indent=1, sort_keys=True)
    print('W01 urgent', sum(v['urgent'] for v in exp['W01']['states'].values()), '| W02 busiest', exp['W02']['busiest'], '| W03 within 100 m', exp['W03']['within_100'], '| W04 top share', exp['W04']['order_share'][0])
