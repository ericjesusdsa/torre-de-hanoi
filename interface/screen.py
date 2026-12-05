"""Interface educacional da Torre de Hanói, usando Pygame."""
import math
import sqlite3
import pygame
from interface.audio import Audio
from interface.credits import CREDITS
from logica.session import GameSession, MAX_NAME, normalize_name
from logica.state import GameState
from logica.movements import move_disk
from dados.history import SQLiteHistory, format_date
from dados.saves import SaveStore
from tutor.auto_solver import solve

W, H = 1120, 720
MODE_NAMES = {"livre": "Modo Livre", "desafio": "Modo Desafio"}
from types import SimpleNamespace

# Paletas da interface; a preferência não altera os dados da partida.
COLOR_THEME = SimpleNamespace(**{'BG': '#123d87',
 'PANEL': '#194b9e',
 'BOARD': '#153c82',
 'EDGE': '#6598df',
 'TEXT': '#ffffff',
 'MUTED': '#d2e6ff',
 'ACCENT': '#93f5e6',
 'ERROR': '#ffd2df',
 'PRIMARY': '#ffdf75',
 'INK': '#10254e',
 'DISKS': ['#ff829d', '#ffda67', '#5ee9d1', '#b9a1ff', '#ffac63'],
 'TOWER_COLORS': {'A': '#9be5ff', 'B': '#dfc5ff', 'C': '#a5f5c5'},
 'TOWER_PANELS': {'A': '#184b94', 'B': '#343f91', 'C': '#176487'},
 'METRIC_COLORS': ['#83dcff', '#ffdf75', '#bbaaff', '#93f5e6'],
 'BACKGROUND_TOP': '#266ed2',
 'BACKGROUND_BOTTOM': '#173d88',
 'BUTTON_DISABLED': ('#23477f', '#5479ac', '#b5c9e5'),
 'BUTTON_PRIMARY_HOVER': '#fff0a7',
 'BUTTON_DANGER_HOVER': '#9c426c',
 'BUTTON_DANGER': '#693968',
 'BUTTON_DANGER_BORDER': '#f2a7bf',
 'BUTTON_HOVER': '#397ac9',
 'BUTTON': '#2359ab',
 'BUTTON_SHADOW': '#15356d',
 'ILLUSTRATION_PANEL': '#2057aa',
 'ILLUSTRATION_CIRCLE': '#2d70c4',
 'ILLUSTRATION_ROD': '#afd9ff',
 'ILLUSTRATION_BASE': '#9ac9f5',
 'HISTORY_ACTIVE': '#267b9e'})

CONTRAST_THEME = SimpleNamespace(**{'BG': '#0b1324',
 'PANEL': '#152238',
 'BOARD': '#101c30',
 'EDGE': '#829ab8',
 'TEXT': '#ffffff',
 'MUTED': '#d4e3f5',
 'ACCENT': '#5eead4',
 'ERROR': '#fda4af',
 'PRIMARY': '#5eead4',
 'INK': '#0b1324',
 'DISKS': ['#5eead4', '#60a5fa', '#a78bfa', '#fbbf24', '#fb7185'],
 'TOWER_COLORS': {'A': '#a8d9ff', 'B': '#e1d4ff', 'C': '#8ef2d5'},
 'TOWER_PANELS': {'A': '#101c30', 'B': '#101c30', 'C': '#101c30'},
 'METRIC_COLORS': ['#a8d9ff', '#fbbf24', '#d4c2ff', '#5eead4'],
 'BACKGROUND_TOP': '#0b1324',
 'BACKGROUND_BOTTOM': '#0b1324',
 'BUTTON_DISABLED': ('#152238', '#829ab8', '#a4b7ce'),
 'BUTTON_PRIMARY_HOVER': '#99f6e4',
 'BUTTON_DANGER_HOVER': '#563146',
 'BUTTON_DANGER': '#382335',
 'BUTTON_DANGER_BORDER': '#fda4af',
 'BUTTON_HOVER': '#29415a',
 'BUTTON': '#152238',
 'BUTTON_SHADOW': '#080e19',
 'ILLUSTRATION_PANEL': '#152238',
 'ILLUSTRATION_CIRCLE': '#20354e',
 'ILLUSTRATION_ROD': '#a8d9ff',
 'ILLUSTRATION_BASE': '#a8d9ff',
 'HISTORY_ACTIVE': '#224453'})


def blend(a, b, t):
    a, b = pygame.Color(a), pygame.Color(b)
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))



class HanoiScreen:
    def __init__(self, total_discos=3):
        pygame.init()
        self.janela = pygame.display.set_mode((W, H), pygame.SCALED)
        pygame.display.set_caption('Torre de Hanói')
        self.high_contrast = False
        self.mode = "livre"
        self.student_name = ""
        self.name_focus = False
        pygame.key.stop_text_input()
        self.record_mode = "livre"
        self.theme = COLOR_THEME
        self.background = self.make_background()
        self.clock = pygame.time.Clock()
        self.fonts = {s: pygame.font.SysFont('segoeui,dejavusans,arial', s, bold=b)
                      for s, b in [(15, False), (17, False), (19, False), (22, True), (30, True), (42, True), (62, True)]}
        self.audio = Audio()
        self.history = SQLiteHistory()
        self.store = SaveStore()
        self.screen = 'menu'
        self.n = max(1, min(5, total_discos))
        self.session = None
        self.buttons = []
        self.selected = None
        self.drag = None
        self.animation = None
        self.message = ''
        self.bad = False
        self.confirm = None
        self.saved = None
        self.checkpoint = None
        self.timeline_offset = 0
        self.refresh_saves()
        self.tutorial_state = GameState(2)
        self.tutorial_moves = list(solve(2))
        self.tutorial_step = 0
        self.demo = False
        self.demo_at = 0
        self.last_autosave = pygame.time.get_ticks()
        self.records = []
        self.pending_records = []
        self.record_status = "concluidas"
        self.pending_page = 0
        self.stats = (0, 0)
        self.bests = []
        self.towers = {a: pygame.Rect(36+i*242, 208, 230, 310) for i,a in enumerate('ABC')}

    def make_background(self):
        """Degradê azul e formas decorativas, renderizados uma vez."""
        surface = pygame.Surface((W, H)).convert()
        if self.high_contrast:
            surface.fill(self.theme.BG)
            return surface
        for y in range(H):
            t = y / (H - 1)
            pygame.draw.line(surface, blend(self.theme.BACKGROUND_TOP, self.theme.BACKGROUND_BOTTOM, t), (0, y), (W, y))
        ornaments = pygame.Surface((W, H), pygame.SRCALPHA)
        for cx, cy, r in [(1040, 38, 182), (1060, 42, 246), (40, 700, 140), (30, 710, 208)]:
            pygame.draw.circle(ornaments, (151, 218, 255, 18), (cx, cy), r, 2)
        for cx, cy, r in [(560, 80, 3), (607, 103, 4), (582, 45, 3), (1100, 580, 5), (17, 480, 4)]:
            pygame.draw.circle(ornaments, (201, 236, 255, 100), (cx, cy), r)
        surface.blit(ornaments, (0, 0))
        return surface

    def txt(self, value, x, y, size=19, color=None, center=False):
        if color is None:
            color = self.theme.TEXT
        surface = self.fonts[size].render(str(value), True, color)
        rect = surface.get_rect(center=(x,y)) if center else surface.get_rect(topleft=(x,y))
        self.janela.blit(surface, rect)
        return rect

    def fit_text(self, value, width, size=17):
        value = str(value)
        font = self.fonts[size]
        if font.size(value)[0] <= width:
            return value
        while value and font.size(value + '…')[0] > width:
            value = value[:-1]
        return value + '…'

    def focus_name(self, active=True):
        self.name_focus = active
        if active:
            pygame.key.start_text_input()
            pygame.key.set_text_input_rect(pygame.Rect(660, 175, 398, 38))
        else:
            pygame.key.stop_text_input()

    def draw_name_field(self):
        self.txt('Nome do Aluno',660,151,17,self.theme.MUTED)
        r = pygame.Rect(660,175,398,38)
        self.panel(r,self.theme.BOARD,self.theme.PRIMARY if self.name_focus else self.theme.EDGE,8)
        value = self.student_name
        # Mostra o final do texto enquanto o aluno digita.
        while value and self.fonts[17].size(value)[0] > r.w-28:
            value = value[1:]
        if self.student_name:
            drawn = self.txt(value,r.x+12,r.y+9,17)
            if self.name_focus and pygame.time.get_ticks()//500%2 == 0:
                pygame.draw.line(self.janela,self.theme.PRIMARY,(drawn.right+2,r.y+8),(drawn.right+2,r.bottom-8),2)
        else:
            self.txt('Digite seu nome',r.x+12,r.y+9,17,self.theme.MUTED)
        self.buttons.append((r,self.focus_name))

    def panel(self, rect, color=None, border=True, radius=16):
        if color is None:
            color = self.theme.PANEL
        if border is True:
            border = self.theme.EDGE
        rect = pygame.Rect(rect)
        pygame.draw.rect(self.janela, color, rect, border_radius=radius)
        if border:
            pygame.draw.rect(self.janela, border, rect, 1, border_radius=radius)

    def button(self, label, rect, callback, primary=False, enabled=True, danger=False):
        rect = pygame.Rect(rect)
        hover = enabled and rect.collidepoint(pygame.mouse.get_pos())
        if not enabled:
            color, border, fg = self.theme.BUTTON_DISABLED
        elif primary:
            color, border, fg = (self.theme.BUTTON_PRIMARY_HOVER if hover else self.theme.PRIMARY), None, self.theme.INK
        elif danger:
            color, border, fg = (self.theme.BUTTON_DANGER_HOVER if hover else self.theme.BUTTON_DANGER), self.theme.BUTTON_DANGER_BORDER, self.theme.ERROR
        else:
            color, border, fg = (self.theme.BUTTON_HOVER if hover else self.theme.BUTTON), self.theme.EDGE, self.theme.TEXT
        if enabled:
            self.panel(rect.move(0, 3), self.theme.BUTTON_SHADOW, None, 10)
        self.panel(rect, color, border, 10)
        self.txt(label, *rect.center, 17, fg, True)
        if enabled:
            self.buttons.append((rect, callback))

    def notify(self, message, bad=False):
        self.message, self.bad = message, bad

    def db_action(self, action):
        try:
            action()
            return True
        except (sqlite3.Error, ValueError, KeyError, TypeError) as exc:
            self.notify('Não foi possível salvar ou carregar os dados.', True)
            print('Dados:', exc)
            return False

    def refresh_saves(self):
        def read():
            self.saved = self.store.get('auto')
            self.checkpoint = self.store.get('checkpoint')
        self.db_action(read)

    def autosave(self):
        if self.session and not self.session.state.is_complete():
            if self.db_action(lambda: self.store.put('auto', self.session)):
                self.saved = self.session.export()
                self.last_autosave = pygame.time.get_ticks()

    def new_game(self, confirmed=False):
        if self.screen == 'menu' and not normalize_name(self.student_name):
            self.notify('Digite o nome do aluno antes de jogar.', True)
            self.focus_name()
            return
        self.focus_name(False)
        if self.saved and not confirmed:
            self.confirm = ('Iniciar uma nova partida?', 'A partida anterior ficará salva no histórico.', lambda: self.new_game(True))
            return
        if self.screen == 'game' and self.session and not self.session.state.is_complete():
            if not self.db_action(lambda: self.store.put('auto', self.session)):
                return
        name = self.session.student_name if self.screen in ('game','victory') and self.session else self.student_name
        session = GameSession(self.n, self.mode, name)
        if not self.db_action(lambda: self.store.new(session)):
            return
        self.session = session
        self.saved, self.checkpoint = session.export(), None
        self.enter_game()

    def continue_game(self, session_id=None):
        self.focus_name(False)
        def load():
            self.session = self.store.activate(session_id or self.saved['id'])
            self.saved = self.session.export()
            self.checkpoint = self.store.get('checkpoint')
            if self.session.state.is_complete():
                raise ValueError('Partida já concluída')
            self.n = self.session.disks
            self.mode = self.session.mode
            self.student_name = self.session.student_name
            self.enter_game()
        self.db_action(load)

    def enter_game(self):
        self.screen = 'game'
        self.selected = self.drag = self.animation = None
        self.timeline_offset = 0
        self.session.resume()
        self.notify('Selecione o disco do topo e escolha a torre de destino.')

    def menu(self):
        self.focus_name(False)
        if self.screen == 'victory' and self.bad:
            self.finish()
            if self.bad:
                return
        if self.screen == 'game' and self.session:
            self.session.pause()
            if self.session.state.is_complete():
                self.finish()
                if self.bad:
                    self.animation = None
                    return
            else:
                self.autosave()
        self.selected = self.drag = self.animation = None
        self.screen = 'menu'
        self.demo = False
        self.refresh_saves()

    def save_checkpoint(self):
        if self.session.mode != "livre":
            self.notify("Pontos de salvamento: apenas no modo livre.", True)
            return
        if self.db_action(lambda: self.store.put('checkpoint', self.session)):
            self.checkpoint = self.session.export()
            self.notify(f'Checkpoint salvo no movimento {self.session.cursor}.')

    def restore_checkpoint(self):
        if self.session.mode != "livre" or not self.checkpoint:
            return
        def restore():
            self.session = self.session.restore(self.checkpoint)
            self.enter_game()
            self.autosave()
            self.notify('Checkpoint restaurado. O esforço acumulado foi preservado.')
        self.db_action(restore)

    def finish(self):
        if self.db_action(lambda: self.store.finish(self.session)):
            self.refresh_saves()
            self.notify('Resultado registrado no banco de dados.')
            self.screen = 'victory'
        else:
            self.screen = 'victory'

    def move(self, a, b):
        disk = self.session.state.top_disk(a)
        ok, _ = self.session.move(a, b)
        self.selected = None
        if not ok:
            self.notify('Movimento inválido: escolha um destino livre ou com disco maior.', True)
            return
        self.audio.play('move')
        self.timeline_offset = 0
        self.animation = (a, b, disk, pygame.time.get_ticks(), len(self.session.state.torres[a]), len(self.session.state.torres[b])-1)
        self.notify(f'Disco {disk}: {a} → {b}. Movimento realizado!')
        if self.session.state.is_complete():
            # Persiste a vitória imediatamente, antes de aguardar a animação final.
            # finish() ao fim da animação é idempotente e pode repetir em caso de falha.
            self.db_action(lambda: self.store.finish(self.session))
        else:
            self.autosave()

    def step_history(self, redo=False):
        if self.session.mode != "livre":
            self.notify("Desfazer e refazer estão disponíveis apenas no modo livre.", True)
            return
        if self.animation or self.drag or self.session.state.is_complete():
            return
        if (self.session.redo() if redo else self.session.undo()):
            self.selected = None
            self.timeline_offset = 0
            self.notify('Movimento refeito.' if redo else 'Movimento desfeito. Você pode refazê-lo.')
            if self.session.state.is_complete():
                self.finish()
            else:
                self.autosave()

    def jump_history(self, cursor):
        if self.session.mode != "livre" or self.animation or self.drag or self.session.state.is_complete():
            return
        while self.session.cursor > cursor:
            self.session.undo()
        while self.session.cursor < cursor:
            self.session.redo()
        self.selected = None
        self.notify(f'Linha do tempo: movimento {cursor}.')
        if self.session.state.is_complete():
            self.finish()
        else:
            self.autosave()

    def tower_at(self, pos):
        return next((a for a,r in self.towers.items() if r.collidepoint(pos)), None)

    def select_game(self, tower):
        if self.selected == tower:
            self.selected = None
            self.notify('Seleção cancelada.')
        elif self.selected:
            self.move(self.selected, tower)
        elif self.session.state.top_disk(tower) is not None:
            self.selected = tower
            self.notify(f'Torre {tower} selecionada. Escolha o destino.')
        else:
            self.notify('A torre está vazia.', True)

    def start_tutorial(self):
        self.screen = 'tutorial'
        self.tutorial_state = GameState(2)
        self.tutorial_step = 0
        self.selected = None
        self.demo = False
        self.notify('Primeiro, selecione a torre A.')

    def tutorial_click(self, tower):
        if self.demo or self.tutorial_step >= len(self.tutorial_moves):
            return
        a,b = self.tutorial_moves[self.tutorial_step]
        if not self.selected and tower == a:
            self.selected = a
            self.notify(f'Agora selecione a torre {b}.')
        elif self.selected == a and tower == b:
            move_disk(self.tutorial_state,a,b)
            self.audio.play('move')
            self.tutorial_step += 1
            self.selected = None
            self.notify('Muito bem! Você concluiu o tutorial.' if self.tutorial_step==3 else 'Correto! Siga o próximo passo.')
        else:
            self.notify('Siga a torre destacada para aprender a solução ótima.', True)

    def toggle_demo(self):
        if self.demo:
            self.demo = False
        else:
            if self.tutorial_step == 3:
                self.start_tutorial()
            self.selected = None
            self.demo = True
            self.demo_at = pygame.time.get_ticks()+900

    def open_records(self):
        def load():
            self.stats = self.history.statistics(self.record_mode)
            self.bests = [self.history.best(n, self.record_mode) for n in range(1,6)]
            self.records = self.history.recent(5, self.record_mode, include_name=True, include_date=True)
            self.pending_records = self.store.pending(self.record_mode)
            self.pending_page = min(self.pending_page, max(0, (len(self.pending_records)-1)//4))
            self.screen = 'records'
        self.db_action(load)

    def clear_records(self):
        if self.db_action(self.history.clear):
            self.open_records()

    def select_record_mode(self, mode):
        self.record_mode = mode
        self.pending_page = 0
        self.open_records()

    def select_record_status(self, status):
        self.record_status = status
        self.pending_page = 0

    def toggle_sound(self):
        self.audio.enabled = not self.audio.enabled

    def toggle_contrast(self):
        self.high_contrast = not self.high_contrast
        self.theme = CONTRAST_THEME if self.high_contrast else COLOR_THEME
        self.background = self.make_background()

    def contrast_checkbox(self):
        """Controle independente do som, presente em todas as telas."""
        rect = pygame.Rect(698, 26, 226, 40)
        hover = rect.collidepoint(pygame.mouse.get_pos())
        self.panel(rect, self.theme.BUTTON_HOVER if hover else self.theme.BUTTON,
                   self.theme.EDGE, 10)
        box = pygame.Rect(rect.x + 12, rect.centery - 10, 20, 20)
        self.panel(box, self.theme.PRIMARY if self.high_contrast else self.theme.BOARD,
                   self.theme.TEXT, 4)
        if self.high_contrast:
            pygame.draw.lines(self.janela, self.theme.INK, False,
                              [(box.x+4, box.y+10), (box.x+8, box.y+14),
                               (box.x+16, box.y+5)], 3)
        self.txt('Alto Contraste', rect.x+43, rect.y+10, 17)
        self.buttons.append((rect, self.toggle_contrast))

    def header(self, subtitle, back=True):
        self.txt('Torre de Hanói', 36, 21, 30, self.theme.PRIMARY)
        self.txt(subtitle, 36, 60, 15, self.theme.MUTED)
        if back:
            self.button('Menu Inicial', (550,26,136,40), self.menu)
        self.contrast_checkbox()
        self.button('Som: '+('Ligado' if self.audio.enabled else 'Desligado'),
                    (936,26,148,40), self.toggle_sound)
        pygame.draw.line(self.janela, self.theme.EDGE, (36,90), (1084,90))

    def metric(self, rect, label, value, note='', accent=None):
        if accent is None:
            accent = self.theme.ACCENT
        self.panel(rect)
        x,y,w,h = rect
        self.panel((x+5,y+14,4,h-28),accent,None,2)
        self.txt(label, x+16,y+10,15,self.theme.MUTED)
        self.txt(value, x+16,y+29,30,accent)
        if note:
            self.txt(note, x+w-12-self.fonts[15].size(note)[0],y+48,15,self.theme.MUTED)

    def draw_disk(self, disk, n, cx, y, highlight=False):
        width = 44 + int(160*disk/n)
        r = pygame.Rect(cx-width//2,y,width,31)
        color = self.theme.DISKS[disk-1]
        self.panel(r.move(0,3), blend(color, self.theme.INK, .57), None, 9)
        self.panel(r, color, self.theme.TEXT if highlight else None, 9)
        pygame.draw.line(self.janela, blend(color, '#ffffff', .58), (r.x+10,r.y+4),(r.right-10,r.y+4),2)
        self.txt(disk, *r.center, 17, self.theme.INK, True)

    def draw_towers(self, state, tutorial=False):
        for a,r in self.towers.items():
            goal = tutorial and self.tutorial_step<3 and a==self.tutorial_moves[self.tutorial_step][bool(self.selected)]
            active = self.selected == a or goal
            tone = self.theme.TOWER_COLORS[a]
            self.panel(r, blend(self.theme.TOWER_PANELS[a], tone, .12 if self.high_contrast else .19) if active else self.theme.TOWER_PANELS[a], tone if active else self.theme.EDGE)
            if active:
                pygame.draw.rect(self.janela,tone,r,3,border_radius=16)
            self.txt(f'TORRE {a}',r.centerx,r.y+23,19,tone,True)
            self.txt({'A':'Origem','B':'Auxiliar','C':'Destino'}[a],r.centerx,r.y+47,15,self.theme.MUTED,True)
            base = r.bottom-27
            self.panel((r.centerx-5,r.y+75,10,base-r.y-75), tone if self.high_contrast else blend(tone, self.theme.INK, .32),None,5)
            self.panel((r.x+9,base,r.w-18,9), tone if self.high_contrast else blend(tone, self.theme.INK, .20),None,4)
            for i,d in enumerate(state.torres[a]):
                if not tutorial and ((self.animation and a==self.animation[1] and d==self.animation[2]) or (self.drag and self.drag[0]==a and self.drag[2] and i==len(state.torres[a])-1)):
                    continue
                self.draw_disk(d,state.total_discos,r.centerx,base-34*(i+1),active and i==len(state.torres[a])-1)
        if not tutorial and self.animation:
            a,b,d,start,source_level,target_level = self.animation
            t=min(1,(pygame.time.get_ticks()-start)/340)
            ra,rb=self.towers[a],self.towers[b]
            y0=ra.bottom-27-34*(source_level+1)
            y1=rb.bottom-27-34*(target_level+1)
            cx=round(ra.centerx+(rb.centerx-ra.centerx)*t)
            y=round(y0+(y1-y0)*t-65*math.sin(math.pi*t))
            self.draw_disk(d,state.total_discos,cx,y,True)
        if not tutorial and self.drag and self.drag[2]:
            a,_,_=self.drag
            x,y=pygame.mouse.get_pos()
            self.draw_disk(state.top_disk(a),state.total_discos,x,y-15,True)

    def draw_menu(self):
        self.header('UFRRJ  /  CIÊNCIA DA COMPUTAÇÃO',False)
        self.txt('Pequenos discos,',36,134,42)
        self.txt('Grandes ideias.',36,203,42,self.theme.PRIMARY)
        self.txt('Um desafio de lógica, estratégia e recursão.',40,291,22,self.theme.MUTED)
        self.txt('Mova toda a pilha de A até C com o menor',40,339,19)
        self.txt('número de movimentos possível.',40,368,19)
        self.button('Como Jogar  →', (40,422,242,50),self.start_tutorial)
        self.button('Recordes e Partidas', (40,487,242,50),self.open_records)
        self.button('Créditos', (40,552,242,50),lambda:setattr(self,'screen','credits'))
        # Pequena ilustração vetorial, sem imagens ou dependências externas.
        self.panel((310,422,290,180),self.theme.ILLUSTRATION_PANEL,self.theme.EDGE,16)
        pygame.draw.circle(self.janela,self.theme.ILLUSTRATION_CIRCLE,(455,506),65)
        self.panel((451,441,8,127),self.theme.ILLUSTRATION_ROD,None,4)
        self.panel((337,568,236,9),self.theme.ILLUSTRATION_BASE,None,4)
        for j,d in enumerate(range(5,0,-1)):
            width = 42+34*d
            disk = pygame.Rect(455-width//2,545-j*25,width,22)
            self.panel(disk.move(0,3),blend(self.theme.DISKS[d-1],self.theme.INK,.57),None,7)
            self.panel(disk,self.theme.DISKS[d-1],None,7)
            pygame.draw.line(self.janela,blend(self.theme.DISKS[d-1],'#ffffff',.58),(disk.x+9,disk.y+4),(disk.right-9,disk.y+4),2)
        self.panel((635,112,449,544),self.theme.PANEL)
        self.txt('NOVA PARTIDA',660,129,15,self.theme.ACCENT)
        self.draw_name_field()
        self.txt('Escolha a Dificuldade',660,223,22)
        self.txt('Quantidade de Discos',660,252,15,self.theme.MUTED)
        for i in range(1,6):
            self.button(str(i),(660+(i-1)*78,274,66,40),lambda i=i:setattr(self,'n',i),primary=self.n==i)
        self.txt(f'{["","Iniciante","Tutorial","Fácil","Normal","Difícil"][self.n]} · mínimo: {2**self.n-1} movimentos',660,322,17,self.theme.MUTED)
        self.txt('Modo de Jogo',660,350,22)
        self.button('Modo Livre',(660,380,193,39),lambda:setattr(self,'mode','livre'),primary=self.mode=='livre')
        self.button('Modo Desafio',(865,380,193,39),lambda:setattr(self,'mode','desafio'),primary=self.mode=='desafio')
        if self.mode == 'livre':
            lines = ('Pratique no seu ritmo: desfaça, refaça', 'e restaure pontos de salvamento.')
        else:
            lines = ('Sem desfazer, refazer ou restaurar.', 'O histórico é apenas para consulta.')
        for i,line in enumerate(lines):
            self.txt(line,660,426+i*22,17,self.theme.TEXT)
        self.button('Jogar  →',(660,486,398,50),self.new_game,True)
        self.button('Continuar Partida',(660,545,398,45),self.continue_game,enabled=bool(self.saved))
        if self.saved:
            mode = MODE_NAMES.get(self.saved.get('mode','livre'),'Modo Livre')
            saved_name = self.saved.get('student_name') or 'Sem nome'
            self.txt(self.fit_text(f'Aluno: {saved_name}',398,15),660,600,15,self.theme.MUTED)
            self.txt(f'{mode} · {self.saved["disks"]} discos · mov. {self.saved["cursor"]}',660,622,15,self.theme.MUTED)
        else:
            self.txt('Nenhuma partida em andamento.',660,603,15,self.theme.MUTED)
        self.txt('PROJETO EDUCACIONAL  •  UFRRJ',40,672,15,self.theme.MUTED)
        self.txt('F2: Alto Contraste',900,672,15,self.theme.MUTED)
        if self.bad:
            self.txt(self.message,40,100,17,self.theme.ERROR)

    def draw_game(self):
        s=self.session
        free = s.mode == 'livre'
        subtitle = f'PARTIDA  /  {s.disks} DISCOS  /  {MODE_NAMES[s.mode].upper()}  /  Aluno: {s.student_name or "Sem nome"}'
        self.header(self.fit_text(subtitle,720,15))
        self.metric((36,110,236,82),'MOVIMENTOS ATUAIS',s.cursor,accent=self.theme.METRIC_COLORS[0])
        self.metric((278,110,236,82),'MÍNIMO IDEAL',s.optimal,accent=self.theme.METRIC_COLORS[1])
        self.metric((520,110,230,82),'TEMPO DE JOGO',f'{int(s.elapsed)//60:02}:{int(s.elapsed)%60:02}',accent=self.theme.METRIC_COLORS[2])
        self.panel((766,110,318,82))
        self.txt('ESFORÇO TOTAL',782,120,15,self.theme.MUTED)
        self.panel((771,124,4,54),self.theme.METRIC_COLORS[3],None,2)
        self.txt(s.attempts,782,140,30,self.theme.METRIC_COLORS[3])
        self.draw_towers(s.state)
        self.panel((766,208,318,310))
        self.txt('Histórico',782,222,22)
        self.txt(f'Posição {s.cursor} / {len(s.moves)}' if free else 'Somente consulta · sem retroceder',782,253,15,self.theme.MUTED)
        max_offset=max(0,len(s.moves)-5)
        self.timeline_offset=min(self.timeline_offset,max_offset)
        end=len(s.moves)-self.timeline_offset
        start=max(0,end-5)
        for j in range(start,end):
            a,b,d=s.moves[j]
            r=pygame.Rect(782,280+(j-start)*34,286,30)
            self.panel(r,self.theme.HISTORY_ACTIVE if j+1==s.cursor else self.theme.BOARD,None,6)
            self.txt(f'{j+1:02}',790,r.y+5,15,self.theme.MUTED)
            pygame.draw.circle(self.janela,self.theme.DISKS[d-1],(836,r.centery),5)
            self.txt(f'Disco {d}   {a} → {b}',850,r.y+4,17,self.theme.TEXT if j<s.cursor else self.theme.MUTED)
            if free and not self.animation:
                self.buttons.append((r,lambda k=j+1:self.jump_history(k)))
        if not s.moves:
            self.txt('Os movimentos aparecerão aqui.',782,293,15,self.theme.MUTED)
        self.button('Anteriores',(782,458,106,36),lambda:setattr(self,'timeline_offset',min(max_offset,self.timeline_offset+5)),enabled=self.timeline_offset<max_offset)
        self.button('Recentes',(896,458,88,36),lambda:setattr(self,'timeline_offset',max(0,self.timeline_offset-5)),enabled=self.timeline_offset>0)
        self.button('Início',(992,458,76,36),lambda:self.jump_history(0),enabled=free and s.cursor>0 and not self.animation)
        self.panel((36,532,1048,48),self.theme.BOARD)
        self.txt(self.message,52,547,17,self.theme.ERROR if self.bad else self.theme.ACCENT)
        ready=not self.animation and not self.drag and not s.state.is_complete()
        self.button('Desfazer',(36,596,132,44),lambda:self.step_history(),enabled=free and ready and s.cursor>0)
        self.button('Refazer',(178,596,132,44),lambda:self.step_history(True),enabled=free and ready and s.cursor<len(s.moves))
        self.button('Reiniciar',(320,596,124,44),self.new_game,enabled=ready)
        self.button('Salvar Ponto',(600,596,174,44),self.save_checkpoint,True,free and ready)
        self.button('Restaurar Ponto',(784,596,300,44),self.restore_checkpoint,enabled=free and ready and bool(self.checkpoint))
        if free:
            self.txt('Ctrl+Z: Desfazer  •  Ctrl+Y: Refazer  •  Ctrl+S: Salvar Ponto',36,666,15,self.theme.MUTED)
            self.txt(f'Checkpoint: movimento {self.checkpoint["cursor"]}' if self.checkpoint else 'Checkpoint: nenhum',840,666,15,self.theme.MUTED)
        else:
            self.txt('Modo Desafio: sem desfazer ou checkpoints. Cada movimento válido conta.',36,666,15,self.theme.MUTED)
            self.txt('Salvamento Automático',930,666,15,self.theme.ACCENT)

    def draw_tutorial(self):
        self.header('APRENDA  /  TUTORIAL GUIADO')
        self.txt('Como Jogar',36,108,42)
        self.txt('Mova os dois discos de A para C em apenas 3 passos.',38,164,19,self.theme.MUTED)
        self.draw_towers(self.tutorial_state,True)
        self.panel((766,208,318,310))
        self.txt('As Três Regras',784,226,22)
        for i,lines in enumerate([('01  Um disco por vez.',),('02  Apenas o disco do topo','      pode ser movido.'),('03  Nunca um disco maior','      sobre um menor.')]):
            for j,line in enumerate(lines):
                self.txt(line,784,269+i*67+j*23,17)
        self.txt('Mínimo = 2ⁿ − 1 movimentos',784,469,17,self.theme.ACCENT)
        explanations=['Leve o menor disco de A para B.','Mova o maior disco de A para C.','Leve o menor de B para C.','Concluído! A recursão resolve partes menores primeiro.']
        self.panel((36,532,1048,70),self.theme.BOARD)
        self.txt(f'Passo {min(self.tutorial_step+1,3)}/3  •  {explanations[self.tutorial_step]}',52,543,19,self.theme.ACCENT)
        self.txt(self.message,52,572,15,self.theme.ERROR if self.bad else self.theme.MUTED)
        self.button('Repetir Tutorial',(36,620,184,46),self.start_tutorial)
        self.button('Pausar Demonstração' if self.demo else 'Ver Solução Automática',(232,620,254,46),self.toggle_demo)
        self.button('Entenda a Recursão',(498,620,245,46),lambda:setattr(self,'screen','learn'))
        self.button('Escolher Dificuldade',(760,620,324,46),self.menu,True)

    def draw_learn(self):
        self.header('APRENDA  /  ALGORITMOS')
        self.txt('Por que funciona?',36,112,42)
        self.txt('Recursão: resolver um problema usando versões menores dele.',36,173,22,self.theme.MUTED)
        for i,(title,body) in enumerate([('1. Liberar o maior disco','Mova os n − 1 discos menores para a torre auxiliar.'),('2. Mover o maior disco','Transfira o maior disco para a torre de destino.'),('3. Repetir o processo','Mova os n − 1 discos da auxiliar para o destino.')]):
            self.panel((36,227+i*112,1048,96))
            self.txt(title,54,244+i*112,22,self.theme.ACCENT)
            self.txt(body,54,280+i*112,19)
        self.txt('T(n) = 2T(n − 1) + 1   →   T(n) = 2ⁿ − 1',36,584,30)
        self.button('Voltar ao Tutorial',(36,646,238,42),self.start_tutorial)
        self.txt('A cada disco extra, o desafio praticamente dobra.',310,657,17,self.theme.MUTED)

    def draw_records(self):
        self.header('DADOS  /  RESULTADOS LOCAIS')
        self.txt('Recordes e Partidas',36,110,42)
        for i,mode in enumerate(('livre','desafio')):
            self.button(MODE_NAMES[mode],(716+i*188,118,180,40),lambda m=mode:self.select_record_mode(m),primary=self.record_mode==mode)
        self.metric((36,173,512,82),'PARTIDAS CONCLUÍDAS',self.stats[0])
        self.metric((564,173,520,82),'SOLUÇÕES IDEAIS',self.stats[1])
        self.panel((36,271,398,326))
        self.txt('Recordes · '+MODE_NAMES[self.record_mode],54,288,22)
        self.txt('Melhor marca de movimentos / tempo',54,320,15,self.theme.MUTED)
        for i,best in enumerate(self.bests):
            self.txt(f'{i+1} disco(s)',54,358+i*43,19)
            self.txt(f'{best[0]} mov. / {best[1]} s' if best else '—',230,358+i*43,19,self.theme.ACCENT if best else self.theme.MUTED)
        self.panel((450,271,634,326))
        self.button('Concluídas',(466,282,288,38),lambda:self.select_record_status('concluidas'),primary=self.record_status=='concluidas')
        self.button(f'Em Andamento ({len(self.pending_records)})',(766,282,302,38),lambda:self.select_record_status('andamento'),primary=self.record_status=='andamento')
        if self.record_status == 'concluidas':
            for i,(n,m,t,p,a,name,finished_at) in enumerate(self.records):
                y = 330+i*50
                date_label = 'Conclusão: ' + format_date(finished_at) if finished_at else 'Data não registrada'
                date_width = self.fonts[15].size(date_label)[0]
                self.txt(self.fit_text(name or 'Sem nome',602-date_width-16,17),466,y,17,self.theme.TEXT)
                self.txt(date_label,1068-date_width,y+2,15,self.theme.MUTED)
                self.txt(f'{n} discos  ·  {m} mov.  ·  {t}s  ·  {p if p is not None else "—"} pts  ·  Concluída',466,y+21,15,self.theme.MUTED)
            if not self.records:
                self.txt('Nenhuma partida concluída neste modo.',466,337,17,self.theme.MUTED)
        else:
            total = len(self.pending_records)
            first = self.pending_page*4
            for i,data in enumerate(self.pending_records[first:first+4]):
                y = 330+i*53
                self.txt(self.fit_text(data.get('student_name') or 'Sem nome',430,17),466,y,17,self.theme.TEXT)
                self.txt(f'{data["disks"]} discos  ·  {data["cursor"]} mov.  ·  {int(data["elapsed"])}s  ·  Em andamento',466,y+18,15,self.theme.MUTED)
                saved_at = data.get('saved_at')
                self.txt('Último salvamento: ' + format_date(saved_at) if saved_at else 'Data não registrada',466,y+34,15,self.theme.MUTED)
                self.button('Continuar',(941,y+3,127,36),lambda sid=data['id']:self.continue_game(sid))
            if not total:
                self.txt('Nenhuma partida em andamento neste modo.',466,337,17,self.theme.MUTED)
            else:
                self.button('Anteriores',(466,550,126,34),lambda:setattr(self,'pending_page',self.pending_page-1),enabled=self.pending_page>0)
                self.txt(f'{self.pending_page+1} / {(total+3)//4}',767,567,15,self.theme.MUTED,True)
                self.button('Próximas',(942,550,126,34),lambda:setattr(self,'pending_page',self.pending_page+1),enabled=first+4<total)
        self.button('Limpar Histórico',(36,624,202,44),lambda:setattr(self,'confirm',('Excluir resultados?','Esta ação não apaga partidas em andamento.',self.clear_records)),danger=True)

    def draw_credits(self):
        self.header('SOBRE  /  EQUIPE')
        self.txt('Créditos',36,112,42)
        for i,line in enumerate(CREDITS):
            self.txt(line,56,185+i*38,19 if i<3 else 15,self.theme.ACCENT if i==0 else self.theme.TEXT)

    def draw_victory(self):
        s=self.session
        self.header('RESULTADO  /  DESAFIO CONCLUÍDO')
        self.panel((190,130,740,480))
        self.txt('Desafio concluído!',560,190,42,self.theme.PRIMARY,True)
        self.txt(self.fit_text('Aluno: '+(s.student_name or 'Sem nome'),680,19),560,230,19,self.theme.MUTED,True)
        self.txt(f'{s.score} / 1000 pontos',560,270,62,self.theme.PRIMARY,True)
        self.txt(f'{s.attempts} movimentos realizados  •  mínimo ideal: {s.optimal}',560,345,22,self.theme.TEXT,True)
        self.txt(f'Tempo: {int(s.elapsed)} s  •  {MODE_NAMES[s.mode]}',560,391,19,self.theme.MUTED,True)
        self.txt(self.message,560,445,17,self.theme.ERROR if self.bad else self.theme.ACCENT,True)
        self.button('Menu Inicial',(270,500,270,56),self.menu)
        self.button('Jogar Novamente',(580,500,270,56),self.new_game,True)
        if self.bad:
            self.button('Tentar Salvar Resultado',(400,566,320,36),self.finish)

    def draw(self):
        self.janela.blit(self.background,(0,0))
        self.buttons=[]
        getattr(self,'draw_'+self.screen)()
        if self.confirm:
            overlay=pygame.Surface((W,H),pygame.SRCALPHA)
            overlay.fill((0,0,0,170))
            self.janela.blit(overlay,(0,0))
            self.buttons=[]
            title,body,action=self.confirm
            self.panel((235,235,650,240),self.theme.PANEL)
            self.txt(title,560,282,30,self.theme.TEXT,True)
            self.txt(body,560,338,17,self.theme.MUTED,True)
            def accept():
                self.confirm=None
                action()
            self.button('Cancelar',(285,390,250,48),lambda:setattr(self,'confirm',None))
            self.button('Confirmar',(585,390,250,48),accept,True)
        pygame.display.flip()

    def run(self):
        running=True
        self.draw()
        while running:
            for event in pygame.event.get():
                if event.type==pygame.QUIT:
                    running=False
                    break
                if event.type == pygame.TEXTINPUT and self.name_focus and self.screen == 'menu' and not self.confirm:
                    value = ''.join(c for c in event.text if c.isprintable())
                    self.student_name = (self.student_name + value)[:MAX_NAME]
                    if self.bad and self.message == 'Digite o nome do aluno antes de jogar.':
                        self.notify('')
                if event.type==pygame.KEYDOWN:
                    if self.name_focus and self.screen == 'menu' and not self.confirm:
                        if event.key == pygame.K_BACKSPACE:
                            self.student_name = self.student_name[:-1]
                        elif event.key == pygame.K_DELETE or (event.key == pygame.K_a and event.mod & pygame.KMOD_CTRL):
                            self.student_name = ''
                        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB, pygame.K_ESCAPE):
                            self.focus_name(False)
                        elif event.key == pygame.K_F2:
                            self.toggle_contrast()
                        continue
                    if event.key==pygame.K_ESCAPE:
                        if self.confirm: self.confirm=None
                        else: self.menu()
                    elif event.key == pygame.K_F2:
                        self.toggle_contrast()
                    elif self.screen=='game' and not self.confirm and not self.animation and not self.drag and event.mod & pygame.KMOD_CTRL:
                        if event.key==pygame.K_z: self.step_history()
                        elif event.key==pygame.K_y: self.step_history(True)
                        elif event.key==pygame.K_s: self.save_checkpoint()
                if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                    if self.name_focus and not pygame.Rect(660,175,398,38).collidepoint(event.pos):
                        self.focus_name(False)
                    for rect,action in reversed(self.buttons):
                        if rect.collidepoint(event.pos):
                            self.audio.play('click')
                            action()
                            self.draw()
                            break
                    else:
                        if not self.confirm and self.screen=='game' and not self.animation:
                            a=self.tower_at(event.pos)
                            if a: self.drag=(a,event.pos,False)
                        elif not self.confirm and self.screen=='tutorial':
                            a=self.tower_at(event.pos)
                            if a: self.tutorial_click(a)
                if event.type==pygame.MOUSEMOTION and self.drag:
                    a,pos,active=self.drag
                    if self.session.state.top_disk(a) is not None and math.dist(pos,event.pos)>9:
                        self.drag=(a,pos,True)
                        self.selected=a
                if event.type==pygame.MOUSEBUTTONUP and event.button==1 and self.drag:
                    a,_,active=self.drag
                    self.drag=None
                    b=self.tower_at(event.pos)
                    if active:
                        if b and b!=a: self.move(a,b)
                        else: self.selected=None
                    elif b==a: self.select_game(a)
            if self.animation and pygame.time.get_ticks()-self.animation[3]>=340:
                self.animation=None
                if self.session.state.is_complete(): self.finish()
            if self.screen=='tutorial' and self.demo and pygame.time.get_ticks()>=self.demo_at:
                a,b=self.tutorial_moves[self.tutorial_step]
                move_disk(self.tutorial_state,a,b)
                self.audio.play('move')
                self.tutorial_step+=1
                self.notify('Acompanhe a solução ótima.')
                self.demo_at=pygame.time.get_ticks()+1000
                if self.tutorial_step==3:
                    self.demo=False
                    self.notify('Solução ótima concluída em três movimentos.')
            if self.screen=='game' and not self.animation and pygame.time.get_ticks()-self.last_autosave>=10000:
                self.last_autosave=pygame.time.get_ticks()
                self.autosave()
            self.draw()
            self.clock.tick(60)
        if self.session and self.screen=='game':
            self.session.pause()
            if self.session.state.is_complete(): self.finish()
            else: self.autosave()
        pygame.quit()


def run_game(total_discos=3):
    HanoiScreen(total_discos).run()
