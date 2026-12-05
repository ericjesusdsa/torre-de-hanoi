import unittest
import tempfile
from pathlib import Path
from logica.state import GameState
from logica.movements import move_disk
from dados.history import SQLiteHistory
from dados.tracker import GameTracker

class GameTests(unittest.TestCase):
    def test_solution(self):
        for n in range(1, 6):
            state = GameState(n)
            tracker = GameTracker(n)
            def solve(k,a,b,c):
                if k:
                    solve(k-1,a,c,b)
                    self.assertTrue(move_disk(state,a,c)[0])
                    tracker.register_move()
                    solve(k-1,b,a,c)
            solve(n,'A','B','C')
            self.assertTrue(state.is_complete())
            self.assertEqual(tracker.movimentos, tracker.optimal_moves())
    def test_invalid(self):
        state = GameState(2)
        move_disk(state,'A','B')
        before = state.snapshot()
        self.assertFalse(move_disk(state,'A','B')[0])
        self.assertEqual(before,state.snapshot())
    def test_history(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'test.db'
            h = SQLiteHistory(path)
            h.add(dict(discos=2,movimentos=3,movimentos_otimos=3,tempo_segundos=10))
            h.add(dict(discos=2,movimentos=5,movimentos_otimos=3,tempo_segundos=8))
            h = SQLiteHistory(path)
            self.assertEqual(h.statistics(), (2, 1))
            self.assertEqual(h.best(2),(3,8))
            self.assertIsNone(h.best(3))
            h.clear()
            self.assertEqual(SQLiteHistory(path).statistics(), (0, 0))
            self.assertIsNone(h.best(2))
