import json
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path

from dados.history import SQLiteHistory
from dados.saves import SaveStore
from logica.session import GameSession
from tutor.auto_solver import solve


class CompletedRegressionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / 'test.db'
        self.store = SaveStore(self.db)
        self.history = SQLiteHistory(self.db)

    def complete(self, mode='livre'):
        s = GameSession(3, mode, 'Ana')
        self.store.new(s)
        s.move('A', 'C')
        self.store.put('auto', s)
        if mode == 'livre':
            self.store.put('checkpoint', s)
        stale = s.export()
        for a, b in list(solve(3))[1:]:
            self.assertTrue(s.move(a, b)[0])
        self.store.finish(s)
        return s, stale

    def test_stale_saves_rejected_in_both_modes(self):
        for mode in ('livre', 'desafio'):
            s, stale = self.complete(mode)
            old = GameSession.load(stale)
            with self.assertRaises(ValueError):
                self.store.put('auto', old)
            with self.assertRaises(ValueError):
                self.store.new(old)
            if mode == 'livre':
                with self.assertRaises(ValueError):
                    self.store.put('checkpoint', old)
            with self.assertRaises(ValueError):
                self.store.activate(s.id)
            self.assertEqual(self.store.pending(mode), [])
            self.store.finish(s)
            self.assertEqual(self.history.statistics(mode)[0], 1)

    def test_repair_legacy_completed_slots_preserves_other_students(self):
        done, stale = self.complete()
        other = GameSession(2, 'livre', 'João')
        self.store.new(other)
        other.move('A', 'B')
        self.store.put('auto', other)
        self.store.put('checkpoint', other)
        before = self.store.pending()
        # Simula banco de uma versão antiga sem registro permanente de conclusão.
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute('DELETE FROM partidas_finalizadas')
            for slot in ('auto', 'checkpoint', f'auto:{done.id}', f'checkpoint:{done.id}'):
                conn.execute('INSERT OR REPLACE INTO salvamentos VALUES (?, ?)', (slot, json.dumps(stale)))
        self.store = SaveStore(self.db)
        self.assertEqual(self.store.pending(), before)
        self.assertEqual(self.store.get('auto')['id'], other.id)
        self.assertEqual(self.store.get('checkpoint')['id'], other.id)
        with closing(sqlite3.connect(self.db)) as conn, conn:
            self.assertFalse(any(json.loads(p)['id'] == done.id for (p,) in conn.execute('SELECT payload FROM salvamentos')))
        self.assertEqual(self.history.statistics()[0], 1)

    def test_existing_stale_entries_not_listed_or_activated(self):
        done, stale = self.complete()
        with closing(sqlite3.connect(self.db)) as conn, conn:
            for slot in ('auto', f'auto:{done.id}'):
                conn.execute('INSERT INTO salvamentos VALUES (?,?)', (slot, json.dumps(stale)))
        self.assertEqual(self.store.pending(), [])
        self.assertIsNone(self.store.get('auto'))
        with self.assertRaises(ValueError):
            self.store.activate(done.id)

    def test_clearing_results_does_not_reopen_completed_session(self):
        done, stale = self.complete()
        other = GameSession(3, 'desafio', 'Bia')
        self.store.new(other)
        self.history.clear()
        self.store = SaveStore(self.db)
        with self.assertRaises(ValueError):
            self.store.put('auto', GameSession.load(stale))
        self.store.finish(done)
        self.assertEqual(self.history.statistics()[0], 0)
        self.assertEqual([p['id'] for p in self.store.pending()], [other.id])
        fresh = GameSession(3, 'livre', 'Ana')
        self.store.new(fresh)
        for a,b in solve(3):
            fresh.move(a,b)
        self.store.finish(fresh)
        self.assertEqual(self.history.statistics()[0], 1)
        self.assertNotEqual(fresh.id, done.id)

    def test_invalid_other_save_does_not_rollback_completion(self):
        s = GameSession(1, 'livre', 'Ana')
        self.store.new(s)
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute('INSERT INTO salvamentos VALUES (?,?)', ('auto:invalid', '{invalid'))
        s.move('A','C')
        self.store.finish(s)
        self.assertEqual(self.history.statistics()[0], 1)
        self.assertEqual(self.store.pending(), [])
        self.assertIsNone(self.store.get('auto'))

    def test_completion_does_not_change_original_timestamp(self):
        done, _ = self.complete()
        before = self.history.recent(include_date=True)
        self.store.finish(done)
        self.assertEqual(self.history.recent(include_date=True), before)
