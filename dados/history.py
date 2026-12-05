"""Persistência de resultados em SQLite, sem servidor externo."""
import sqlite3
from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone


def format_date(value):
    """Exibe datas UTC no horário local do computador."""
    if not value:
        return 'Data não registrada'
    try:
        date = datetime.fromisoformat(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return date.astimezone().strftime('%d/%m/%Y às %H:%M')
    except (ValueError, TypeError, OverflowError):
        return 'Data não registrada'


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

            columns = {row[1] for row in conn.execute('PRAGMA table_info(partidas)')}
            for name, definition in [('pontos', 'INTEGER'), ('assistida', 'INTEGER NOT NULL DEFAULT 0'), ('session_id', 'TEXT'), ('modo', "TEXT NOT NULL DEFAULT 'anterior'"), ('nome_aluno', "TEXT NOT NULL DEFAULT ''"), ('concluida_em', 'TEXT')]:
                if name not in columns:
                    conn.execute(f'ALTER TABLE partidas ADD COLUMN {name} {definition}')
            conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS partidas_session ON partidas(session_id)')
            # IDs finalizados sobrevivem à limpeza do histórico, sem guardar dados pessoais.
            conn.execute('CREATE TABLE IF NOT EXISTS partidas_finalizadas (session_id TEXT PRIMARY KEY NOT NULL)')
            conn.execute('INSERT OR IGNORE INTO partidas_finalizadas SELECT session_id FROM partidas WHERE session_id IS NOT NULL')

    def recent(self, limit=8, mode=None, include_name=False, include_date=False):
        with closing(sqlite3.connect(self.path)) as conn:
            query = 'SELECT discos,movimentos,tempo_segundos,pontos,modo' + (',nome_aluno' if include_name else '') + (',concluida_em' if include_date else '') + ' FROM partidas'
            if mode is not None:
                return conn.execute(query + ' WHERE modo=? ORDER BY id DESC LIMIT ?', (mode, limit)).fetchall()
            return conn.execute(query + ' ORDER BY id DESC LIMIT ?', (limit,)).fetchall()

    def add(self, result):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('''INSERT INTO partidas
                (discos, movimentos, movimentos_otimos, tempo_segundos, nome_aluno, concluida_em)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)''', (result['discos'], result['movimentos'],
                result['movimentos_otimos'], result['tempo_segundos'], result.get('nome_aluno', '')))

    def clear(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('DELETE FROM partidas')

    def best(self, disks, mode="anterior"):
        with closing(sqlite3.connect(self.path)) as conn:
            row = conn.execute('SELECT MIN(movimentos), MIN(tempo_segundos) FROM partidas WHERE discos = ? AND modo = ?', (disks, mode)).fetchone()
            return row if row[0] is not None else None

    def statistics(self, mode=None):
        with closing(sqlite3.connect(self.path)) as conn:
            query = 'SELECT COUNT(*), COALESCE(SUM(movimentos = movimentos_otimos), 0) FROM partidas'
            if mode is not None:
                return conn.execute(query + ' WHERE modo=?', (mode,)).fetchone()
            return conn.execute(query).fetchone()
