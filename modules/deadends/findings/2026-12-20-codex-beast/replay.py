"""Run with Python, passing the 628113d5 checkout and a directory of <commit>.csv snapshots."""
import csv
import hashlib
import itertools
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]) / 'modules/pocket-kin/train'))
import hearth
from functools import lru_cache
hearth.kin.trait_words = lru_cache(None)(hearth.kin.trait_words)

def read(rev):
    with (Path(sys.argv[2]) / (rev + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

base = read('628113d5')
adds = {}
for rev in ('1df08a2b', '0c8a7951', '996f05ab', 'c4d40a0c'):
    rows = read(rev)
    assert rows[:len(base)] == base
    adds[rev] = rows[len(base):]
original = hearth.kin.R
hearth.kin.R = lambda name: current if name == 'character-lines' else original(name)
hearth.system = lambda: ''  # persona text does not affect the split

def split():
    parts = hearth.character_examples()
    train, held = ({e['messages'][1]['content'] for e in parts[k]} for k in ('train','test'))
    assert not train & held
    return train, held

out = csv.writer(sys.stdout, lineterminator='\n')
out.writerow('batches home old_held old_held_to_train old_train_to_held fixed_held fixed_total'.split())
for hearth.MID, home in hearth.HOME_OF.items():
    current = base
    old_train, old_held = split()
    for count in range(1, 5):
        for batch in itertools.combinations(adds, count):
            current = base + [r for rev in batch for r in adds[rev]]
            train, held = split()
            prompts = train | held
            assert old_train | old_held <= prompts
            fresh = prompts - old_train - old_held
            fixed = old_held | {p for p in fresh if int(hashlib.sha256(p.encode()).hexdigest(), 16) % 5 == 0}
            assert not (old_train & fixed or old_held & (prompts - fixed))
            out.writerow(['+'.join(batch), home, len(old_held), len(old_held & train),
                          len(old_train & held), len(fixed), len(prompts)])
