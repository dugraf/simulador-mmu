"""
Modelo de EVENTO produzido pela MMU a cada acesso.

Desacopla a LÓGICA (mmu.py) da APRESENTAÇÃO: a MMU apenas registra eventos
estruturados; quem renderiza são o CLI (display.py) e a interface gráfica
(app.py - Streamlit). Cada evento também carrega um "retrato" (snapshot) da
tabela de frames logo após o acesso, permitindo navegar a simulação passo a
passo na timeline visual.
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class FrameSnap:
    """Retrato de um frame da memória principal em um instante."""

    ocupado: bool
    pid: Optional[int]
    page: Optional[int]
    last_use: int


@dataclass
class Despejo:
    """Descreve a página vítima escolhida pelo LRU em uma substituição."""

    frame: int
    vpid: int
    vpagina: int
    last_use: int


@dataclass
class Evento:
    """Tudo o que aconteceu em um único acesso a endereço virtual."""

    seq: int                 # instante lógico (relógio da MMU) / ordem global
    pid: int                 # processo que gerou o acesso
    va: int                  # endereço virtual
    pagina: int              # nº da página virtual
    offset: int              # deslocamento dentro da página
    hit: bool                # True = página residente; False = page fault
    frame: int               # frame físico resultante
    pa: int                  # endereço físico
    conteudo: str            # trecho do conteúdo acessado
    carga_modo: Optional[str]      # None (hit), "livre" ou "lru"
    despejo: Optional[Despejo]     # preenchido quando houve substituição LRU
    frames: List[FrameSnap]        # snapshot da memória principal após o acesso
