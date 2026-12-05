"""Partida com linha do tempo, pontuação e serialização independente do Pygame."""
import time
import uuid
from logica.state import GameState
from logica.movements import move_disk


MAX_NAME = 40


def normalize_name(value):
    if not isinstance(value, str) or any(not c.isprintable() for c in value):
        raise ValueError('Nome inválido')
    name = ' '.join(value.split())
    if len(name) > MAX_NAME:
        raise ValueError('Nome muito longo')
    return name


class GameSession:
    def __init__(self, disks=3, mode="livre", student_name=""):
        if not isinstance(disks, int) or not 1 <= disks <= 5:
            raise ValueError('Quantidade de discos inválida')
        if mode not in ("livre", "desafio"):
            raise ValueError("Modo inválido")
        self._mode = mode
        self._student_name = normalize_name(student_name)
        self.state = GameState(disks)
        self.id = uuid.uuid4().hex
        self.moves = []
        self.cursor = 0
        self.attempts = 0
        self._elapsed = 0.0
        self._started = None

    @property
    def mode(self):
        return self._mode

    @property
    def student_name(self):
        return self._student_name

    @property
    def disks(self):
        return self.state.total_discos

    @property
    def optimal(self):
        return 2 ** self.disks - 1

    @property
    def score(self):
        return round(1000 * self.optimal / max(self.optimal, self.attempts)) if self.state.is_complete() else 0

    @property
    def elapsed(self):
        return self._elapsed + (time.monotonic() - self._started if self._started is not None else 0)

    def resume(self):
        if self._started is None and not self.state.is_complete():
            self._started = time.monotonic()

    def pause(self):
        self._elapsed = self.elapsed
        self._started = None

    def move(self, origin, target):
        if self.state.is_complete():
            return False, 'A partida já terminou.'
        disk = self.state.top_disk(origin) if origin in self.state.torres else None
        ok, message = move_disk(self.state, origin, target)
        if ok:
            del self.moves[self.cursor:]
            self.moves.append((origin, target, disk))
            self.cursor += 1
            self.attempts += 1
            if self.state.is_complete():
                self.pause()
        return ok, message

    def undo(self):
        if self.mode == "desafio" or self.cursor == 0:
            return False
        a, b, _ = self.moves[self.cursor - 1]
        if not move_disk(self.state, b, a)[0]:
            raise RuntimeError("Histórico inconsistente")
        self.cursor -= 1
        return True

    def redo(self):
        if self.mode == "desafio" or self.cursor == len(self.moves):
            return False
        a, b, _ = self.moves[self.cursor]
        if not move_disk(self.state, a, b)[0]:
            raise RuntimeError("Histórico inconsistente")
        self.cursor += 1
        self.attempts += 1
        if self.state.is_complete():
            self.pause()
        return True

    def export(self):
        return dict(version=2, id=self.id, disks=self.disks, mode=self.mode, student_name=self.student_name, moves=[list(m) for m in self.moves],
                    cursor=self.cursor, attempts=self.attempts, elapsed=self.elapsed)

    @classmethod
    def load(cls, data):
        if data['version'] not in (1, 2):
            raise ValueError('Versão de salvamento desconhecida')
        s = cls(data['disks'], data['mode'] if data['version'] == 2 else 'livre', data.get('student_name', ''))
        s.id = data['id']
        for a, b, d in data['moves']:
            if a not in s.state.torres or s.state.top_disk(a) != d or not s.move(a, b)[0]:
                raise ValueError('Histórico de movimentos inválido')
        cursor = data['cursor']
        if not isinstance(cursor, int) or not 0 <= cursor <= len(s.moves):
            raise ValueError('Posição inválida')
        if s.mode == 'desafio' and (cursor != len(s.moves) or data['attempts'] != cursor):
            raise ValueError('Histórico incompatível com modo desafio')
        while s.cursor > cursor:
            s.undo()
        if data['attempts'] < len(s.moves) or not 0 <= data['elapsed'] < float('inf'):
            raise ValueError('Métricas inválidas')
        s.attempts = data['attempts']
        s._elapsed = data['elapsed']
        s._started = None
        return s

    def restore(self, data):
        if self.mode != "livre":
            raise ValueError("Checkpoints disponíveis apenas no modo livre")
        other = self.load(data)
        if self.id != other.id or self.mode != other.mode or self.student_name != other.student_name or other.state.is_complete():
            raise ValueError('Checkpoint de outra partida ou já concluído')
        other.attempts = max(self.attempts, other.attempts)
        other._elapsed = max(self.elapsed, other.elapsed)
        return other

    def summary(self):
        return dict(discos=self.disks, movimentos=self.attempts, movimentos_otimos=self.optimal,
                    tempo_segundos=int(self.elapsed), pontos=self.score, modo=self.mode,
                    session_id=self.id, nome_aluno=self.student_name)
