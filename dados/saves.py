"""Salvamento local de várias partidas, com checkpoint individual."""
import json
import sqlite3
from datetime import datetime, timezone
from contextlib import closing
from dados.history import DEFAULT_DB, SQLiteHistory
from logica.session import GameSession


class SaveStore:
    def __init__(self, path=DEFAULT_DB):
        self.path = path
        SQLiteHistory(path)
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            conn.execute('CREATE TABLE IF NOT EXISTS salvamentos (slot TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            # Migra slots antigos, exceto os que pertencem a partidas finalizadas.
            self._repair(conn, migrate=True)

    @staticmethod
    def _set(conn, slot, payload):
        conn.execute('INSERT OR REPLACE INTO salvamentos VALUES (?, ?)', (slot, payload))

    @staticmethod
    def _read(conn, slot):
        row = conn.execute('SELECT payload FROM salvamentos WHERE slot=?', (slot,)).fetchone()
        return row[0] if row else None

    @staticmethod
    def _finalized(conn, session_id):
        return conn.execute('SELECT 1 FROM partidas_finalizadas WHERE session_id=?', (session_id,)).fetchone() is not None

    @classmethod
    def _require_pending(cls, conn, session_id):
        if cls._finalized(conn, session_id):
            raise ValueError('Partida já concluída')

    @classmethod
    def _entries(cls, conn):
        rows = conn.execute("SELECT payload FROM salvamentos WHERE slot LIKE 'auto:%' ORDER BY rowid DESC").fetchall()
        entries = []
        for (payload,) in rows:
            try:
                data = json.loads(payload)
                if not cls._finalized(conn, data['id']) and not GameSession.load(data).state.is_complete():
                    entries.append(data)
            except (ValueError, KeyError, TypeError, AttributeError, RuntimeError, IndexError):
                # Um salvamento inválido não pode impedir a conclusão de outra partida.
                continue
        return entries

    @classmethod
    def _repair(cls, conn, migrate=False):
        # Exclui todos os slots ligados a IDs finalizados, inclusive aliases legados.
        for slot, payload in conn.execute('SELECT slot,payload FROM salvamentos').fetchall():
            try:
                data = json.loads(payload)
                sid = data['id']
            except (ValueError, TypeError, KeyError):
                continue
            if cls._finalized(conn, sid):
                conn.execute('DELETE FROM salvamentos WHERE slot=?', (slot,))
            elif migrate and slot in ('auto', 'checkpoint'):
                conn.execute('INSERT OR IGNORE INTO salvamentos VALUES (?, ?)', (f'{slot}:{sid}', payload))
        entries = cls._entries(conn)
        active = cls._read(conn, 'auto')
        try:
            active_id = json.loads(active)['id'] if active else None
        except (ValueError, TypeError, KeyError):
            active_id = None
        chosen = next((e for e in entries if e['id'] == active_id), entries[0] if entries else None)
        conn.execute("DELETE FROM salvamentos WHERE slot IN ('auto','checkpoint')")
        if chosen is not None:
            cls._activate(conn, chosen['id'])

    @classmethod
    def _activate(cls, conn, session_id):
        cls._require_pending(conn, session_id)
        payload = cls._read(conn, f'auto:{session_id}')
        if payload is None:
            raise ValueError('Partida não encontrada')
        session = GameSession.load(json.loads(payload))
        if session.state.is_complete():
            raise ValueError('Partida já concluída')
        conn.execute("DELETE FROM salvamentos WHERE slot IN ('auto','checkpoint')")
        cls._set(conn, 'auto', payload)
        checkpoint = cls._read(conn, f'checkpoint:{session_id}')
        if checkpoint is not None and session.mode == 'livre':
            cls._set(conn, 'checkpoint', checkpoint)
        return session

    @staticmethod
    def _payload(session):
        data = session.export()
        data['saved_at'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
        return json.dumps(data)

    def put(self, slot, session):
        if slot not in ('auto', 'checkpoint'):
            raise ValueError('Slot inválido')
        if slot == 'checkpoint' and session.mode != 'livre':
            raise ValueError('Checkpoint indisponível no modo desafio')
        if session.state.is_complete():
            raise ValueError('Partida já concluída')
        payload = self._payload(session)
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            self._require_pending(conn, session.id)
            self._set(conn, f'{slot}:{session.id}', payload)
            active = self._read(conn, 'auto')
            if active is None and slot == 'auto':
                self._activate(conn, session.id)
            elif active is not None and json.loads(active)['id'] == session.id:
                self._set(conn, slot, payload)

    def get(self, slot):
        with closing(sqlite3.connect(self.path)) as conn:
            payload = self._read(conn, slot)
            if payload is None:
                return None
            data = json.loads(payload)
            return None if self._finalized(conn, data['id']) else data

    def pending(self, mode=None):
        """Uma entrada por partida não concluída, da mais recente à mais antiga."""
        with closing(sqlite3.connect(self.path)) as conn:
            entries = self._entries(conn)
        return [data for data in entries if mode is None or data.get('mode', 'livre') == mode]

    def activate(self, session_id):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            return self._activate(conn, session_id)

    def new(self, session):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            self._require_pending(conn, session.id)
            self._set(conn, f'auto:{session.id}', self._payload(session))
            self._activate(conn, session.id)

    def finish(self, session):
        if not session.state.is_complete():
            raise ValueError('Partida ainda não concluída')
        r = session.summary()
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute('BEGIN IMMEDIATE')
            if not self._finalized(conn, session.id):
                conn.execute('''INSERT OR IGNORE INTO partidas
                    (discos,movimentos,movimentos_otimos,tempo_segundos,pontos,modo,session_id,nome_aluno,concluida_em)
                    VALUES (:discos,:movimentos,:movimentos_otimos,:tempo_segundos,:pontos,:modo,:session_id,:nome_aluno,CURRENT_TIMESTAMP)''', r)
                conn.execute('INSERT INTO partidas_finalizadas(session_id) VALUES (?)', (session.id,))
            # Remoção de salvamentos e registro do resultado na mesma transação.
            conn.execute('DELETE FROM salvamentos WHERE slot IN (?, ?)', (f'auto:{session.id}', f'checkpoint:{session.id}'))
            self._repair(conn)
