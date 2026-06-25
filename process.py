"""
Um "processo leve" do enunciado, modelado como uma thread (threading.Thread).

Cada processo gera uma sequência de endereços virtuais DENTRO do seu próprio
espaço de endereçamento e pede à MMU que os traduza/acesse. Para o vídeo, os
acessos são gerados com uma semente (random.Random) -> reprodutíveis. Parte
dos acessos reincide em páginas já usadas (localidade), evidenciando HITs e o
comportamento do LRU.
"""

import random
import threading
import time

import config


class Processo(threading.Thread):
    """Processo leve que emite acessos a endereços virtuais à MMU."""

    def __init__(self, pid: int, tamanho: int, mmu, n_acessos: int,
                 seed: int, atraso: float = 0.0):
        super().__init__(name=f"P{pid}")
        self.pid = pid
        self.tamanho = tamanho
        self.mmu = mmu
        self.n_acessos = n_acessos
        self.atraso = atraso
        # Gerador próprio por processo, derivado da semente global + pid:
        # garante reprodutibilidade independente da ordem das threads.
        self.rng = random.Random(seed + pid)
        # Maior endereço virtual válido para este processo.
        self.max_addr = tamanho - 1
        # Nº de páginas que o processo ocupa.
        self.n_paginas = (tamanho + config.PAGE_SIZE - 1) // config.PAGE_SIZE

    def _proximo_endereco(self) -> int:
        quentes = min(self.n_paginas, 4)
        if self.rng.random() < 0.8:
            pagina = self.rng.randrange(quentes)
        else:
            pagina = self.rng.randrange(self.n_paginas)

        base = pagina * config.PAGE_SIZE
        # Offset aleatório dentro da página, sem ultrapassar o tamanho real.
        limite = min(config.PAGE_SIZE, self.tamanho - base)
        offset = self.rng.randrange(limite)
        return base + offset

    def run(self) -> None:
        for _ in range(self.n_acessos):
            va = self._proximo_endereco()
            self.mmu.access(self.pid, va)
            if self.atraso:
                time.sleep(self.rng.uniform(0, self.atraso))
