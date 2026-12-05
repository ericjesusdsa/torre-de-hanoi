import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from dados.history import SQLiteHistory
from dados.saves import SaveStore
from logica.session import GameSession
from tutor.auto_solver import solve


class ModeTests(unittest.TestCase):
    def test_challenge_rejects_undo_redo_restore(self):
        s = GameSession(3, 'desafio')
        s.move('A', 'C')
        before = s.export()
        self.assertFalse(s.undo())
        self.assertFalse(s.redo())
        with self.assertRaises(ValueError):
            s.restore(before)
        self.assertEqual(before, s.export())
        self.assertTrue(s.move('C', 'A')[0])
        self.assertEqual(s.attempts, 2)

    def test_challenge_rejects_checkpoint_and_bad_payload(self):
        with tempfile.TemporaryDirectory() as d:
            store = SaveStore(Path(d)/'test.db')
            s = GameSession(3, 'desafio')
            store.new(s)
            s.move('A','C')
            store.put('auto',s)
            with self.assertRaises(ValueError):
                store.put('checkpoint',s)
            self.assertIsNone(store.get('checkpoint'))
            loaded = GameSession.load(store.get('auto'))
            self.assertEqual(loaded.mode,'desafio')
            self.assertEqual(loaded.state.snapshot(),s.state.snapshot())
            payload = loaded.export(); payload['cursor'] = 0
            with self.assertRaises(ValueError):
                GameSession.load(payload)

    def test_legacy_save_migrates_to_free(self):
        s = GameSession(3)
        s.move('A','C'); s.undo()
        payload = s.export(); payload.pop('mode'); payload['version']=1
        payload['assisted']=True
        restored = GameSession.load(payload)
        self.assertEqual(restored.mode,'livre')
        self.assertTrue(restored.redo())
        self.assertEqual(restored.export()['version'],2)

    def test_rankings_separate_modes_and_legacy(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'test.db'
            h=SQLiteHistory(db)
            h.add(dict(discos=2,movimentos=3,movimentos_otimos=3,tempo_segundos=5))
            store=SaveStore(db)
            for mode in ('livre','desafio'):
                s=GameSession(2,mode); store.new(s)
                for a,b in solve(2):
                    self.assertTrue(s.move(a,b)[0])
                self.assertEqual(s.score,1000)
                store.finish(s)
            self.assertEqual(h.statistics(),(3,3))
            for mode in ('livre','desafio','anterior'):
                self.assertEqual(h.statistics(mode),(1,1))
                self.assertEqual(h.recent(mode=mode)[0][-1],mode)
                self.assertEqual(h.best(2,mode)[0],3)

    def test_old_database_schema_migrates_without_data_loss(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'test.db'
            with closing(sqlite3.connect(path)) as conn, conn:
                conn.execute('CREATE TABLE partidas (id INTEGER PRIMARY KEY, discos INTEGER, movimentos INTEGER, movimentos_otimos INTEGER, tempo_segundos INTEGER, assistida INTEGER DEFAULT 0)')
                conn.execute('INSERT INTO partidas VALUES (1,2,3,3,5,1)')
            h=SQLiteHistory(path)
            self.assertEqual(h.recent(mode='anterior'),[(2,3,5,None,'anterior')])
            self.assertEqual(h.statistics('desafio'),(0,0))

    def test_mode_cannot_change_mid_session(self):
        s=GameSession(2,'desafio')
        with self.assertRaises(AttributeError):
            s.mode='livre'
        with self.assertRaises(ValueError):
            GameSession(2,'outro')
