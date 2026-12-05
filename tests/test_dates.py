import json
import sqlite3
from contextlib import closing
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from dados.history import SQLiteHistory, format_date
from dados.saves import SaveStore
from logica.session import GameSession


class DateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / 'test.db'
        self.store = SaveStore(self.db)

    def test_pending_date_updates_only_on_save(self):
        s = GameSession(3, 'livre', 'Ana')
        with patch('dados.saves.datetime') as clock:
            clock.now.return_value = datetime(2026, 12, 5, 18, 0, tzinfo=timezone.utc)
            self.store.new(s)
            first = self.store.pending()[0]['saved_at']
            self.assertEqual(first, '2026-12-05T18:00:00+00:00')
            clock.now.return_value = datetime(2026, 12, 5, 18, 12, tzinfo=timezone.utc)
            self.store.activate(s.id)
            self.assertEqual(self.store.pending()[0]['saved_at'], first)
            self.store.put('checkpoint', s)
            self.assertEqual(self.store.pending()[0]['saved_at'], first)
            self.store.put('auto', s)
            self.assertEqual(self.store.pending()[0]['saved_at'], '2026-12-05T18:12:00+00:00')
        self.assertEqual(SaveStore(self.db).pending(), self.store.pending())
        SQLiteHistory(self.db).clear()
        self.assertEqual(self.store.pending()[0]['saved_at'], '2026-12-05T18:12:00+00:00')

    def test_completed_date_persisted(self):
        for mode in ('livre', 'desafio'):
            s = GameSession(1, mode, 'Ana')
            self.store.new(s)
            s.move('A','C')
            self.store.finish(s)
            row = SQLiteHistory(self.db).recent(mode=mode, include_name=True, include_date=True)[0]
            self.assertEqual(row[-2], 'Ana')
            self.assertTrue(datetime.fromisoformat(row[-1]))
            self.assertRegex(format_date(row[-1]), r'\d{2}/\d{2}/\d{4} às \d{2}:\d{2}')
        self.assertFalse(self.store.pending())

    def test_legacy_pending_has_no_invented_date(self):
        s = GameSession(3)
        with closing(sqlite3.connect(self.db)) as conn, conn:
            conn.execute('INSERT INTO salvamentos VALUES (?,?)', (f'auto:{s.id}', json.dumps(s.export())))
        self.assertIsNone(self.store.pending()[0].get('saved_at'))
        self.assertEqual(format_date(None), 'Data não registrada')
        self.store.put('auto', self.store.activate(s.id))
        self.assertTrue(self.store.pending()[0]['saved_at'])

    def test_legacy_results_without_timestamp(self):
        db = self.db.with_name('legacy.db')
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute('CREATE TABLE partidas (id INTEGER PRIMARY KEY, discos INTEGER, movimentos INTEGER, movimentos_otimos INTEGER, tempo_segundos INTEGER, modo TEXT)')
            conn.execute("INSERT INTO partidas VALUES (1,2,3,3,4,'livre')")
        history = SQLiteHistory(db)
        self.assertIsNone(history.recent(include_date=True)[0][-1])
        s = GameSession(1); store = SaveStore(db); store.new(s); s.move('A','C'); store.finish(s)
        self.assertIsNotNone(history.recent(include_date=True)[0][-1])

    def test_utc_conversion(self):
        date = datetime(2026,12,5,23,58,tzinfo=timezone.utc)
        expected = date.astimezone().strftime('%d/%m/%Y às %H:%M')
        self.assertEqual(format_date('2026-12-05 23:58:00'), expected)
        self.assertEqual(format_date(date.isoformat()), expected)
        self.assertEqual(format_date('invalid'), 'Data não registrada')
