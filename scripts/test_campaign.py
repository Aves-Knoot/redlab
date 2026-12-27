"""Regression tests against the real release evaluator, no server downloads."""

import contextlib
import io
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import campaign as c


def rows(d):
    with contextlib.closing(sqlite3.connect(d / "campaign.sqlite")) as db:
        return db.execute(
            "SELECT id,target,gene,metrics,seq FROM candidates ORDER BY seq"
        ).fetchall()


class Campaign(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name)
        self.cfg = dict(
            c.read(c.ROOT / "examples/campaign.json"), batch=8, evaluations=56, workers=1
        )
        log = contextlib.redirect_stdout(io.StringIO())
        log.__enter__()
        self.addCleanup(log.__exit__, None, None, None)

    def test_corrupt_candidate_cannot_be_promoted(self):
        with contextlib.closing(sqlite3.connect(":memory:")) as db:
            c.schema(db)
            db.execute("INSERT INTO candidates(id,target,gene,metrics,seq,discovered) VALUES(?,?,?,?,?,?)",
                       ("unexpected", "2x2", "{}", "{}", 1, 0))
            state = {"targets": {"2x2": {"front": ["unexpected"], "attempts": 0}}}
            with self.assertRaisesRegex(ValueError, "Corrupt candidate ID"):
                c.promote(db, state, self.d, None, self.cfg)
            self.assertFalse((self.d/"promotions").exists())

    def test_restart_and_worker_determinism(self):
        a, b = self.d / "a", self.d / "b"
        partial = c.run_campaign(self.cfg, a, 2)
        self.assertEqual(partial["unique"], 16)
        (a / "STOP").touch()
        stopped = c.run_campaign(self.cfg, a)
        self.assertEqual(stopped["reason"], "stopped")
        self.assertEqual(len(rows(a)), 16)
        (a / "STOP").unlink()
        final = c.run_campaign(self.cfg, a)
        self.assertEqual(final["unique"], 56)
        self.assertEqual(final["reason"], "budget")
        self.assertTrue(all(s["unique"] for s in final["targets"].values()))
        c.run_campaign(dict(self.cfg, workers=2), b)
        self.assertEqual(rows(a), rows(b))
        with self.assertRaises(ValueError):
            c.run_campaign(dict(self.cfg, seed=37), a)

    def test_batch_failure_is_atomic(self):
        d = self.d / "r"
        c.run_campaign(self.cfg, d, 1)
        before = rows(d)
        with patch.object(c, "checkpoint", side_effect=RuntimeError("interrupted")):
            with self.assertRaises(RuntimeError):
                c.run_campaign(self.cfg, d, 1)
        self.assertEqual(rows(d), before)
        c.run_campaign(self.cfg, d, 1)
        self.assertEqual(len(rows(d)), 16)

    def test_budget_limits(self):
        for opts in (
            dict(workers=0),
            dict(weights={"bad": 1}),
            dict(memory_mib=12),
            dict(batch=0),
            dict(verify_every=1, memory_mib=512),
        ):
            with self.assertRaises(ValueError):
                c.validate(dict(self.cfg, **opts))
        with patch.object(c, "usage", return_value=(99999, 0)):
            r = c.run_campaign(self.cfg, self.d / "memory")
            self.assertEqual((r["reason"], r["unique"]), ("memory", 0))

    def test_frontier_ties(self):
        f = {}

        def keep(k, n, t):
            return c.retain(f, k, dict(volume=20, placed=n, open=t, close=3, bounce=0))

        self.assertTrue(keep("a", 10, 4))
        self.assertFalse(keep("b", 10, 4))
        self.assertTrue(keep("c", 11, 2))
        self.assertTrue(keep("d", 10, 2))
        self.assertEqual(set(f), {"d"})

    def test_random_visits_guided_space(self):
        spec = {"pairs": [[[1, 2]]], "routes": 20}
        for t in ("2x2", "rp56"):

            def population(strategy):
                space = c.Space(t, spec, 10, strategy)
                return {c.pack(g) for i in range(space.n) if (g := space.gene(i)) is not None}

            self.assertEqual(population("guided"), population("random"))

    def test_union_and_mismatch(self):
        d = self.d / "source"
        c.run_campaign(self.cfg, d, 1)
        s = c.combine(self.d / "union", [d, d])
        self.assertEqual((s["unique"], s["duplicates"]), (8, 8))
        with contextlib.closing(sqlite3.connect(d / "campaign.sqlite")) as db:
            db.execute("UPDATE candidates SET id='corrupt' WHERE seq=1")
            db.commit()
        with self.assertRaisesRegex(ValueError, "Corrupt"):
            c.combine(self.d / "bad", [d])
