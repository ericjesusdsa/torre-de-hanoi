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


class PendingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / 'test.db'
        self.store = SaveStore(self.db)

    def create(self, name, mode='livre'):
        s = GameSession(3, mode, name)
        self.store.new(s)
        s.move('A', 'C')
        self.store.put('auto', s)
        return s

    def test_multiple_pending_and_modes(self):
        a = self.create('Ana')
        b = self.create('João', 'desafio')
        c = self.create('Ana')
        self.store = SaveStore(self.db)
        self.assertEqual([p['id'] for p in self.store.pending()], [c.id,b.id,a.id])
        self.assertEqual([p['id'] for p in self.store.pending('livre')], [c.id,a.id])
        self.assertEqual([p['id'] for p in self.store.pending('desafio')], [b.id])
        resumed = self.store.activate(a.id)
        self.assertEqual(resumed.state.snapshot(), a.state.snapshot())
        self.assertEqual(resumed.student_name, 'Ana')
        self.assertEqual(self.store.get('auto')['id'], a.id)

    def test_individual_checkpoints(self):
        a = self.create('Ana')
        self.store.put('checkpoint', a)
        a.move('A', 'B'); self.store.put('auto', a)
        b = self.create('João')
        self.assertIsNone(self.store.get('checkpoint'))
        self.store.put('checkpoint', b)
        resumed = self.store.activate(a.id)
        self.assertEqual(resumed.cursor, 2)
        self.assertEqual(resumed.restore(self.store.get('checkpoint')).cursor, 1)
        self.store.activate(b.id)
        self.assertEqual(self.store.get('checkpoint')['id'], b.id)

    def test_clear_completed_preserves_all_pending_and_checkpoints(self):
        a = self.create('Ana'); self.store.put('checkpoint', a)
        b = self.create('João', 'desafio')
        c = GameSession(1, 'livre', 'Alice'); self.store.new(c)
        c.move('A','C'); self.store.finish(c)
        h = SQLiteHistory(self.db)
        self.assertEqual(h.statistics()[0], 1)
        pending_before = self.store.pending()
        h.clear()
        self.assertEqual(h.statistics()[0], 0)
        self.assertEqual(self.store.pending(), pending_before)
        self.assertEqual(self.store.get('auto')['id'], b.id)
        self.store.activate(a.id)
        self.assertEqual(self.store.get('checkpoint')['id'], a.id)

    def test_finish_moves_only_one_session_to_completed(self):
        a = self.create('Ana')
        b = self.create('João')
        a = self.store.activate(a.id)
        for x,y in list(solve(3))[1:]:
            self.assertTrue(a.move(x,y)[0])
        self.store.finish(a); self.store.finish(a)
        self.assertEqual([p['id'] for p in self.store.pending()], [b.id])
        self.assertEqual(self.store.get('auto')['id'], b.id)
        self.assertEqual(SQLiteHistory(self.db).recent(include_name=True)[0][-1], 'Ana')
        self.assertEqual(SQLiteHistory(self.db).statistics()[0], 1)

    def test_legacy_slots_migrate_once(self):
        s = GameSession(3, 'livre', 'Ana')
        s.move('A','C')
        with closing(sqlite3.connect(self.db)) as conn, conn:
            for slot in ('auto','checkpoint'):
                conn.execute('INSERT INTO salvamentos VALUES (?,?)', (slot,json.dumps(s.export())))
        for _ in range(2):
            self.store = SaveStore(self.db)
            self.assertEqual([p['id'] for p in self.store.pending()], [s.id])
        self.store.new(GameSession(2, 'desafio', 'João'))
        restored = self.store.activate(s.id)
        self.assertEqual(restored.cursor, 1)
        self.assertEqual(self.store.get('checkpoint')['id'], s.id)
