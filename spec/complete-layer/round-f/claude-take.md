# Round F, Claude's blind take (sealed before reading any other take)

Written 2026-12-24 by Claude (Opus 5.5, the thread that keeps the complete-layer map). The sha256 of this file as first committed is the seal.

## The example question as a request

```
keyset: member where
    first_seen within 90 days
  and exists relative_of [relation in (parent|child|sibling|spouse) and active]
        -> member where exists ~member_key -> stay where admit_date within 30 days
  and exists ~member_key -> claim where (dx_code in valueset(measure:diabetes_care.denominator)
                                         or proc_code in valueset(measure:diabetes_care.denominator))
                                    and service_date within 365 days
```

`within N days` is measured back from the question's as-of date, never from today. `first_seen` is not a typed column: it is the earliest `learned_at` of the key in the store, so "recently added" stays honest under replays.

## Rows, not code

- `rel:` rows declare a same-kind relationship: `rel_kind=member`, `rel_attr=relative_key`, `rel_type_attr=relation`, `symmetric=yes`, `span=valid_from|valid_to`. They become edges like any join, so `via` and the graph surface already understand them.
- `window:` rows name reusable windows (`recent_stay = admit_date, 30, day`). A request may write one inline.
- Value sets are metadata edges: `term:dx_code` values link to `valueset:` entities, valid by date, and to the measure that uses them. A key set walks them like data edges, so membership is checked on the service date.
- Trees are `tree:` rows (child, parent, valid span). Closure is a generated surface, witnessed against a recursive walk on S0. Cycles and two parents on one date are held, not drawn.

## Joints

Q1 resolves each hop's attributes. Q1b runs the audience gate on every attribute any hop reads, and so does the mart check. Q3 binds every window to the as-of date. Q5b compiles each `exists` as a semi-join with its own key set, so no hop multiplies rows. A new joint, Q5c hops, writes one receipt line per hop: rule, keys in, keys out and a sample of keys that fell out.

## The view

Left to right: a path funnel (8,259 members, then 412 recently added, then 37 with a relative in a recent stay, then 12 who qualify), each hop a pill you can open to its rule and the keys that dropped. On the right, the 12 and their relatives as a small network, with the relationship type on each edge and the stay drawn as a badge on the relative. Flip buttons (tall, star, mart, tree, network) keep the key set and as-of date, so the totals don't move. A selection in the network becomes a key flag. With reduced motion on, the funnel is static and transitions are cuts.

## What I'd watch for

- A relative who is also the person under another ID (an identity merge problem, not a relationship).
- Symmetric relationships counted twice.
- A value set edited later qualifying someone for an earlier year.
- Rights: a restricted relationship type (for example, a guardian link) must hide its edge without hiding the person.
