import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dados.history import SQLiteHistory
from dados.saves import SaveStore
from logica.session import GameSession
from tutor.auto_solver import solve


class SessionTests(unittest.TestCase):
    def test_undo_redo_and_branch(self):
        s=GameSession(3)
        self.assertTrue(s.move('A','C')[0])
        self.assertTrue(s.move('A','B')[0])
        before=s.state.snapshot()
        self.assertFalse(s.move('A','B')[0])
        self.assertEqual(s.state.snapshot(),before)
        self.assertTrue(s.undo())
        self.assertEqual(s.cursor,1)
        self.assertTrue(s.redo())
        self.assertEqual(s.state.snapshot(),before)
        self.assertEqual(s.attempts,3)
        self.assertTrue(s.undo())
        self.assertTrue(s.move('C','B')[0])
        self.assertFalse(s.redo())
        self.assertEqual(s.cursor,len(s.moves))
        self.assertEqual(s.mode, "livre")

    def test_restore_keeps_effort(self):
        s=GameSession(3)
        s.move('A','C')
        checkpoint=s.export()
        s.move('A','B')
        restored=s.restore(checkpoint)
        self.assertEqual(restored.cursor,1)
        self.assertEqual(restored.attempts,2)
        self.assertEqual(restored.mode, "livre")
        self.assertEqual(restored.state.snapshot(),{'A':[3,2],'B':[],'C':[1]})
        with self.assertRaises(ValueError):
            GameSession(3).restore(checkpoint)

    def test_serialization_preserves_future(self):
        s=GameSession(3)
        s.move('A','C'); s.move('A','B'); s.undo()
        restored=GameSession.load(s.export())
        self.assertEqual(restored.state.snapshot(),s.state.snapshot())
        self.assertTrue(restored.redo())
        self.assertEqual(restored.cursor,2)

    def test_invalid_save_rejected(self):
        s=GameSession(3)
        s.move('A','C')
        payload=s.export(); payload['moves'][0][2]=3
        with self.assertRaises(ValueError): GameSession.load(payload)

    def test_timer_pause_resume(self):
        with patch('logica.session.time.monotonic',side_effect=[10,15,50,54]):
            s=GameSession(2); s.resume(); s.pause()
            self.assertEqual(s.elapsed,5)
            s.resume(); s.pause()
            self.assertEqual(s.elapsed,9)

    def test_optimal_solutions(self):
        for n in range(1,6):
            s=GameSession(n)
            for a,b in solve(n): self.assertTrue(s.move(a,b)[0])
            self.assertTrue(s.state.is_complete())
            self.assertEqual(s.attempts,s.optimal)
            self.assertEqual(s.score,1000)

    def test_sqlite_persistence_and_finish(self):
        with tempfile.TemporaryDirectory() as directory:
            db=Path(directory)/'test.db'
            h=SQLiteHistory(db)
            h.add(dict(discos=2,movimentos=3,movimentos_otimos=3,tempo_segundos=5))
            st=SaveStore(db); s=GameSession(2); st.new(s)
            s.move('A','B'); st.put('checkpoint',s); st.put('auto',s)
            st=SaveStore(db)
            s=GameSession.load(st.get('auto'))
            self.assertEqual(s.state.snapshot(),{'A':[2],'B':[1],'C':[]})
            s=s.restore(st.get('checkpoint'))
            s.move('A','C'); s.move('B','C')
            st.finish(s); st.finish(s)
            self.assertIsNone(st.get('auto')); self.assertIsNone(st.get('checkpoint'))
            self.assertEqual(h.statistics(),(2,2))
            self.assertEqual(h.best(2),(3,5))
            self.assertEqual(h.recent()[0][-1],"livre")

    def test_new_game_replaces_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            st=SaveStore(Path(directory)/'test.db')
            s=GameSession(2); st.new(s); st.put('checkpoint',s)
            other=GameSession(3); st.new(other)
            self.assertIsNone(st.get('checkpoint'))
            self.assertEqual(st.get('auto')['id'],other.id)
