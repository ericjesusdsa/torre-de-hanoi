"""Persistência de resultados em SQLite, sem servidor externo."""
import sqlite3
from pathlib import Path
from contextlib import closing

DEFAULT_DB = Path(__file__).resolve().parent / 'resultados.db'


class SQLiteHistory:
    def __init__(self, path=DEFAULT_DB):
        self.path = path
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS partidas (
                id INTEGER PRIMARY KEY,
                discos INTEGER NOT NULL CHECK(discos BETWEEN 1 AND 5),
                movimentos INTEGER NOT NULL CHECK(movimentos >= 0),
                movimentos_otimos INTEGER NOT NULL,
                tempo_segundos INTEGER NOT NULL CHECK(tempo_segundos >= 0),
                concluida_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )''')

    def add(self, result):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('''INSERT INTO partidas
                (discos, movimentos, movimentos_otimos, tempo_segundos)
                VALUES (?, ?, ?, ?)''', (result['discos'], result['movimentos'],
                result['movimentos_otimos'], result['tempo_segundos']))

    def clear(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('DELETE FROM partidas')

    def best(self, disks):
        with closing(sqlite3.connect(self.path)) as conn:
            row = conn.execute('SELECT MIN(movimentos), MIN(tempo_segundos) FROM partidas WHERE discos = ?', (disks,)).fetchone()
            return row if row[0] is not None else None

    def statistics(self):
        with closing(sqlite3.connect(self.path)) as conn:
            return conn.execute('SELECT COUNT(*), COALESCE(SUM(movimentos = movimentos_otimos), 0) FROM partidas').fetchone()
