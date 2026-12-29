"""Run with python -m unittest -v test_quote_queue."""

import sqlite3
import unittest
from contextlib import closing
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

from quote_queue import Event, open_queue, pending, record


class QuoteQueueTests(unittest.TestCase):
    def setUp(self):
        self.db = open_queue()
        self.addCleanup(self.db.close)
        self.receipt = Event("E1", "Q1", "received")

    def test_retries_and_separate_receipts_yield_one_draft(self):
        batch = [self.receipt, self.receipt, Event("E2", "Q1", "received")]
        self.assertEqual(record(self.db, batch), 2)
        self.assertEqual(record(self.db, batch), 0)
        self.assertEqual(pending(self.db), ["Q1"])

    def test_closure_wins_in_every_delivery_order_and_only_for_its_quote(self):
        for kind in ("reply", "booking"):
            events = [self.receipt, Event("E2", "Q1", kind), Event("E3", "Q2", "received")]
            for order in permutations(events):
                with self.subTest(order=order), closing(open_queue()) as db:
                    for event in order:
                        record(db, [event])
                    self.assertEqual(pending(db), ["Q2"])

    def test_conflicting_id_rolls_back_the_entire_batch(self):
        record(self.db, [self.receipt])
        reply = Event("E2", "Q1", "reply")
        with self.assertRaisesRegex(ValueError, "E1"):
            record(self.db, [reply, Event("E1", "Q2", "received")])
        self.assertEqual(pending(self.db), ["Q1"])
        self.assertEqual(record(self.db, [reply]), 1)
        self.assertEqual(pending(self.db), [])

    def test_missing_id_and_unknown_kind_are_rejected(self):
        with self.assertRaises(ValueError):
            record(self.db, [Event(" ", "Q1", "received")])
        with self.assertRaises(sqlite3.IntegrityError):
            record(self.db, [self.receipt, Event("E2", "Q1", "unknown")])
        self.assertEqual(pending(self.db), [])

    def test_disk_backed_retries_survive_reopening(self):
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "events.sqlite3")
            reply = Event("E2", "Q1", "reply")
            with closing(open_queue(path)) as db:
                record(db, [self.receipt])
            with closing(open_queue(path)) as db:
                self.assertEqual(pending(db), ["Q1"])
                self.assertEqual(record(db, [self.receipt, reply]), 1)
            with closing(open_queue(path)) as db:
                self.assertEqual(record(db, [self.receipt, reply]), 0)
                self.assertEqual(pending(db), [])


if __name__ == "__main__":
    unittest.main()
