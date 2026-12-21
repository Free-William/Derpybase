"""Reconcile Studio's room-type comparison directly to the licensed hotel archive."""
import csv
import gzip
import hashlib
import unittest
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[2] / 'data/examples/hotel-bookings/raw'


class RoomSwapTests(unittest.TestCase):
    def test_all_groups(self):
        with (RAW / 'MANIFEST.csv').open(encoding='utf8') as stream:
            manifest = next(csv.DictReader(stream))
        self.assertEqual(manifest['licence'], 'CC BY 4.0')
        archive = RAW / manifest['file']
        seasons = {month: season for season, months in (
            ('Winter', 'December January February'), ('Spring', 'March April May'),
            ('Summer', 'June July August'), ('Autumn', 'September October November')
        ) for month in months.split()}
        expected = defaultdict(lambda: [0, 0, 0, 0])
        with gzip.open(archive, 'rb') as stream:
            self.assertEqual(hashlib.sha256(stream.read()).hexdigest(), manifest['sha256'])
        with gzip.open(archive, 'rt', encoding='utf8', newline='') as stream:
            for row in csv.DictReader(stream):
                if row['reservation_status'] != 'Check-Out':
                    continue
                a, b = row['reserved_room_type'], row['assigned_room_type']
                totals = expected[row['hotel'].capitalize(), seasons[row['arrival_date_month']],
                                  a, b, str(int(a != b)), row['is_repeated_guest']]
                totals[0] += 1
                totals[1] += int(row['stays_in_weekend_nights']) + int(row['stays_in_week_nights'])
                totals[2] += int(row['total_of_special_requests'])
                totals[3] += int(row['booking_changes'])
        with (HERE / 'data/room-swap.csv').open(encoding='utf8') as stream:
            for row in csv.DictReader(stream):
                key = tuple(row[k] for k in ('name', 'season', 'reserved_room_type',
                                              'assigned_room_type', 'room_changed', 'is_repeated_guest'))
                self.assertEqual(expected.pop(key), [int(row[k]) for k in
                                 ('rows', 'nights', 'special_requests', 'booking_changes')])
        self.assertFalse(expected)
