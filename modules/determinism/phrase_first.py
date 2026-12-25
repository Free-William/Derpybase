# SPDX-License-Identifier: Apache-2.0
"""W05 shadow only. A syntactic hit cannot replace inference. Replay with python phrase_first.py LOCAL_MISS_FILE.csv."""
import csv
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

MODULES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULES / 'derpish'))
import derpish
import did_you_mean


class Router:
    def __init__(self, log, person='', scope='studio'):
        self.log, self.person, self.scope = Path(log), person, scope
        self.words = did_you_mean.Words()
        self.language = derpish.Language()
        self.phrases = sorted({r['phrasing'] for r in derpish.phrasings(self.language)})

    def __call__(self, ask, model):
        readings = self.words.read(ask, self.person, self.scope)
        questions = [r['question'] for r in readings if r['how'] == 'open']
        plan = derpish.pathway(self.language, ask)
        if questions or (plan['reading'] and plan['unclear']):
            return 'hold', questions or plan['unclear']
        if plan['plain']:
            return 'hit', plan['plain']
        self.record(ask)
        return 'miss', model(ask)

    def record(self, ask):
        # Similarity orders suggestions only. It cannot authorize a reading.
        text = ' '.join(ask.lower().split())
        score, phrase = max((SequenceMatcher(None, text, p).ratio(), p) for p in self.phrases)
        with self.log.open('a', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            if not f.tell():
                writer.writerow(['ask', 'nearest_phrase', 'score'])
            writer.writerow([ask, phrase, round(score, 6)])


if __name__ == '__main__':
    route = Router(sys.argv[1])
    with (MODULES / 'terrain/derpish-gaps/asks/fresh1/rows/tree.csv').open(encoding='utf-8') as f:
        counts = Counter(route(r['ask'], lambda _: None)[0] for r in csv.DictReader(f))
    print(dict(counts), 'hit rate %.2f%%' % (100 * counts['hit'] / sum(counts.values())))
