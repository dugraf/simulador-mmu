"""
Tabela de páginas de um processo: estrutura que mapeia cada página virtual
para um frame da memória principal.

Cada processo tem sua própria PageTable com N_PAGES entradas (128). A MMU
mantém um dicionário pid -> PageTable.
"""

from dataclasses import dataclass
from typing import Optional

import config


@dataclass
class PageTableEntry:
    """Uma entrada da tabela de páginas (uma página virtual)."""

    valid: bool = False          # bit de validade: página está em um frame?
    frame: Optional[int] = None  # frame físico onde a página está carregada
    last_use: int = 0            # "relógio" lógico do último acesso (para LRU)
    referencia: int = 0          # nº de vezes que a página foi acessada (stats)


class PageTable:
    """Tabela de páginas de um processo (128 entradas)."""

    def __init__(self, pid: int):
        self.pid = pid
        self.entradas = [PageTableEntry() for _ in range(config.N_PAGES)]

    def get(self, pagina: int) -> PageTableEntry:
        return self.entradas[pagina]

    def mapear(self, pagina: int, frame: int, instante: int) -> None:
        """Marca a página como presente no frame indicado."""
        e = self.entradas[pagina]
        e.valid = True
        e.frame = frame
        e.last_use = instante

    def invalidar(self, pagina: int) -> None:
        """Remove o mapeamento de uma página (quando ela é despejada)."""
        e = self.entradas[pagina]
        e.valid = False
        e.frame = None

    def tocar(self, pagina: int, instante: int) -> None:
        """Registra um acesso (atualiza o relógio LRU e o contador)."""
        e = self.entradas[pagina]
        e.last_use = instante
        e.referencia += 1
