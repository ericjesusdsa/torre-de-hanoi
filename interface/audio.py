"""Efeitos curtos sintetizados em memória, sem música ou arquivos de áudio."""
import math
from array import array
import pygame

class Audio:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2)
            rate, fmt, channels = pygame.mixer.get_init()
            if fmt != -16:
                return
            for name, freq, duration in [('click', 650, .045), ('move', 880, .11)]:
                count = int(rate * duration)
                samples = array('h')
                for i in range(count):
                    value = int(6500 * math.sin(2*math.pi*freq*i/rate) * (1-i/count) * min(1,i/100))
                    samples.extend([value]*channels)
                self.sounds[name] = pygame.mixer.Sound(buffer=samples.tobytes())
        except pygame.error:
            pass

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()
