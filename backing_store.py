"""
Representa a MEMÓRIA VIRTUAL de cada processo como um arquivo em disco
(o "swap" / área de troca). É deste arquivo que a MMU copia o bloco de dados
para um frame da memória principal quando ocorre uma falta de página
(item 8a do enunciado: "o bloco de dados do arquivo correspondente ao frame
é copiado para a memória principal").

Cada processo possui um arquivo `data/P<pid>.bin` cujo tamanho é o tamanho
do processo (entre 1 byte e 1 MB). Cada página é preenchida com um conteúdo
identificável, de modo que ao exibir o conteúdo acessado fique evidente de
qual processo/página/offset o dado veio.
"""

import os

import config

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


class BackingStore:
    """Área de troca em disco para um único processo (sua memória virtual)."""

    def __init__(self, pid: int, tamanho: int):
        if not (1 <= tamanho <= config.MEM_VIRTUAL):
            raise ValueError(
                f"Tamanho do processo deve estar entre 1 byte e 1 MB "
                f"(recebido: {tamanho})"
            )
        self.pid = pid
        self.tamanho = tamanho
        # Nº de páginas que o processo realmente ocupa (arredonda para cima).
        self.n_paginas = (tamanho + config.PAGE_SIZE - 1) // config.PAGE_SIZE
        self.path = os.path.join(DATA_DIR, f"P{pid}.bin")
        self._criar_arquivo()

    def _criar_arquivo(self) -> None:
        """Gera o arquivo de backing store com conteúdo identificável por página."""
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(self.path, "wb") as f:
            for pagina in range(self.n_paginas):
                bloco = self._gerar_bloco(pagina)
                f.write(bloco)

    def _gerar_bloco(self, pagina: int) -> bytes:
        # Cria 8 KB de conteúdo para uma página.
        rotulo = f"P{self.pid}|pg={pagina:03d}|".encode("ascii")
        # Preenche os 8 KB repetindo o rótulo (corta no tamanho exato da página).
        repeticoes = (config.PAGE_SIZE // len(rotulo)) + 1
        return (rotulo * repeticoes)[: config.PAGE_SIZE]

    def read_page(self, pagina: int) -> bytes:
        """
        Lê o bloco de 8 KB de uma página a partir do arquivo (memória virtual).
        Simula a cópia do dado do disco para um frame na memória principal.
        """
        if not (0 <= pagina < self.n_paginas):
            raise IndexError(
                f"Página {pagina} fora do espaço do processo P{self.pid} "
                f"(0..{self.n_paginas - 1})"
            )
        with open(self.path, "rb") as f:
            f.seek(pagina * config.PAGE_SIZE)
            return f.read(config.PAGE_SIZE)
