# SPDX-License-Identifier: Apache-2.0
"""A separate household register. Nothing in scoring or feed generation reads this stream."""
import csv
import random
from pathlib import Path

import sim


def write(out, ids, sample, seed, first, last):
    folder = Path(out) / 'relationships'
    folder.mkdir(exist_ok=True)
    rng = random.Random('gearwell/kin/' + str(seed))
    members = set(ids)
    homes, links = [], []

    def edge(a, b, kind, end=''):
        links.append((a['member_id'], b['person_id'], kind, first + '-01', end))

    # Finish the sample before drawing any additional household, even on a full build.
    for part, group in enumerate((members & sample, members - sample)):
        order = sorted(group)
        rng.shuffle(order)
        if not part:
            for mid in order[:3]:
                homes.append(dict(household_id='HH0', person_id='P%d' % len(homes), member_id=mid))
            for case in sim.rows('relative_cases.csv'):
                a, b = int(case['source']), int(case['target'])
                if max(a, b) < len(homes):
                    end = sim.ym_str(sim.add_months(sim.parse_ym(last), -1)) + '-01'
                    edge(homes[a], homes[b], case['relationship'], end if case['end'] else '')
            order = order[3:]
        while order:
            size = rng.choice((1, 2, 2, 3, 4))
            household = 'HH%d' % len(homes)
            head = None
            for _ in range(min(size, len(order))):
                person = dict(household_id=household, person_id='P%d' % len(homes), member_id=order.pop())
                homes.append(person)
                if head is None:
                    head = person
                else:
                    edge(head, person, rng.choice(('sibling', 'cousin')))
    with (folder / 'households.csv').open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, ['household_id', 'person_id', 'member_id'])
        w.writeheader()
        w.writerows(homes)
    with (folder / 'relatives.csv').open('w', encoding='utf8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['member_id', 'relative_id', 'relationship', 'valid_from', 'valid_to'])
        w.writerows(links)
