# Reader packet 41

Use a fresh context. Read only this packet. Work alone. Rate each reply first for charm from 1 (off-putting) through 3 (neutral) to 5 (delightful). Then reconstruct each row independently from its own words. Never fill a gap from another reply. Use null for lost fields. Finally mark sharp true only if the answer says what to do and why, preserving applicable limits, uncertainty, dates and counts. Note any defect by ID separately.

Return model name and a JSON object keyed by letter. Each value is [row, charm_integer, sharp_boolean]. Use numbers for counts and these ordered arrays for rows.

- ["refuse", coins_available, load_cost]
- ["hold", missing_field, coins_left] (use the field name as spoken)
- ["join", kept_table, lookup_table, key, output_count, matches_per_matched_visit, unmatched_count] (lowercase table and key names, only use join for one output per visit)
- ["ask", first_desk, any_leg, disputed_walk_ins] (only for an open choice)
- ["minimum", boxes, hours, families_per_hour, served]
- ["fix", affected_weekday, learned_weekday, old_total, new_total] (capitalize weekdays, only for a single-day change)

