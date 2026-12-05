import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from dados.history import SQLiteHistory
from dados.saves import SaveStore
from logica.session import GameSession, normalize_name
from tutor.auto_solver import solve


class StudentNameTests(unittest.TestCase):
    def test_name_preserves_accents_and_case(self):
        s = GameSession(3, 'livre', '  João   D’Ávila  ')
        self.assertEqual(s.student_name, 'João D’Ávila')
        self.assertEqual(s.export()['student_name'], s.student_name)
        self.assertEqual(s.summary()['nome_aluno'], s.student_name)
        with self.assertRaises(AttributeError):
            s.student_name = 'Outra pessoa'

    def test_invalid_name(self):
        for name in ('a'*41, 'Ana\nMaria', None):
            with self.assertRaises(ValueError):
                normalize_name(name)
        self.assertEqual(normalize_name('   '), '')

    def test_autosave_and_checkpoint_preserve_name(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d)/'test.db'
            store = SaveStore(db)
            s = GameSession(3, 'livre', 'Ana Beatriz')
            store.new(s)
            s.move('A','C')
            store.put('checkpoint',s)
            s.move('A','B')
            store.put('auto',s)
            store = SaveStore(db)
            resumed = GameSession.load(store.get('auto'))
            self.assertEqual(resumed.student_name,'Ana Beatriz')
            restored = resumed.restore(store.get('checkpoint'))
            self.assertEqual(restored.student_name,'Ana Beatriz')
            self.assertEqual(restored.cursor,1)
            bad = store.get('checkpoint'); bad['student_name'] = 'Outro aluno'
            with self.assertRaises(ValueError):
                resumed.restore(bad)

    def test_results_identify_students_in_both_modes(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d)/'test.db'
            store = SaveStore(db)
            for mode,name in [('livre','Maria Clara'), ('desafio','João Pedro')]:
                s = GameSession(2,mode,name); store.new(s)
                for a,b in solve(2):
                    s.move(a,b)
                store.finish(s); store.finish(s)
            history = SQLiteHistory(db)
            self.assertEqual(history.recent(mode='livre',include_name=True),[(2,3,0,1000,'livre','Maria Clara')])
            self.assertEqual(history.recent(mode='desafio',include_name=True),[(2,3,0,1000,'desafio','João Pedro')])

    def test_old_results_and_saves_without_names(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'test.db'
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute('CREATE TABLE partidas (id INTEGER PRIMARY KEY, discos INTEGER, movimentos INTEGER, movimentos_otimos INTEGER, tempo_segundos INTEGER, modo TEXT)')
                conn.execute("INSERT INTO partidas VALUES (1,2,3,3,4,'livre')")
            h=SQLiteHistory(db)
            self.assertEqual(h.recent(mode='livre',include_name=True),[(2,3,4,None,'livre','')])
            payload=GameSession(2).export(); payload.pop('student_name')
            self.assertEqual(GameSession.load(payload).student_name,'')

    def test_clearing_results_does_not_remove_current_student(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'test.db'
            store=SaveStore(db); s=GameSession(3,'desafio','Alice')
            store.new(s)
            SQLiteHistory(db).clear()
            self.assertEqual(GameSession.load(store.get('auto')).student_name,'Alice')
