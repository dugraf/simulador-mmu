"""
Orquestração da simulação usada pela interface gráfica (app.py). Cria a MMU,
registra os processos leves, dispara as threads e aguarda o término.

Mantém a montagem da simulação separada da visualização: a interface só pede
para `executar(...)` e depois lê `mmu.eventos` / `mmu.stats`.
"""

from typing import List, Tuple

import config
from mmu import MMU
from process import Processo

# Tamanhos padrão dos processos (um pequeno e outros maiores, p/ disputa
# didática pelos 8 frames). P0: ~10 páginas; P1: ~40; P2: ~80. As escolhas
# aqui foram arbitrárias
TAMANHOS_PADRAO = [
    10 * config.PAGE_SIZE,
    40 * config.PAGE_SIZE,
    80 * config.PAGE_SIZE,
]


def tamanho_do_processo(pid: int) -> int:
    return TAMANHOS_PADRAO[pid % len(TAMANHOS_PADRAO)]


def executar(
    seed: int = 1,
    acessos: int = 20,
    n_processos: int = 2,
    atraso: float = 0.0,
) -> Tuple[MMU, List[Tuple[int, int]]]:
    n_proc = max(2, n_processos)  # o enunciado exige no mínimo dois
    mmu = MMU()

    processos = []
    infos: List[Tuple[int, int]] = []
    for pid in range(n_proc):
        tamanho = tamanho_do_processo(pid)
        mmu.registrar_processo(pid, tamanho)
        processos.append(Processo(pid, tamanho, mmu, acessos, seed, atraso))
        infos.append((pid, tamanho))

    # Dispara os processos leves (threads) e aguarda o término.
    for p in processos:
        p.start()
    for p in processos:
        p.join()

    return mmu, infos
