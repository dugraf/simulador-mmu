"""
NÚCLEO do simulador: a Unidade de Gerenciamento de Memória (MMU).

A MMU é responsável por:
  - manter a tabela de páginas de cada processo e a tabela de frames;
  - traduzir o endereço virtual (memória virtual) em endereço físico
    (memória principal);
  - detectar e tratar a falta de página (page fault);
  - carregar a página em um frame livre OU, se não houver, escolher uma
    página vítima pelo algoritmo de substituição (LRU) e despejá-la.
    
Concorrência: como vários "processos leves" (threads) usam a mesma MMU, todo o
caminho de `access()` roda sob um único `threading.Lock`, garantindo corretude
da tabela de frames compartilhada (modelo: multithreading simples).
"""

import threading
from dataclasses import dataclass
from typing import Optional

import config
from backing_store import BackingStore
from evento import Despejo, Evento, FrameSnap
from page_table import PageTable


@dataclass
class Frame:
    ocupado: bool = False
    pid: Optional[int] = None       # processo dono da página carregada
    page: Optional[int] = None      # número da página virtual carregada
    last_use: int = 0               # relógio lógico do último acesso (LRU)
    dados: Optional[bytes] = None   # conteúdo (8 KB) copiado do backing store


class MMU:
    #Unidade de gerenciamento de memória compartilhada pelos processos.

    def __init__(self):
        # Memória principal: N_FRAMES frames de 8 KB.
        self.frames = [Frame() for _ in range(config.N_FRAMES)]
        
        # Tabela de páginas e backing store por processo.
        self.page_tables: dict[int, PageTable] = {}
        self.backing: dict[int, BackingStore] = {}
        
        # Exclusão mútua para o estado compartilhado.
        self.lock = threading.Lock()
        
        # Relógio lógico monotônico: cada acesso recebe um instante crescente.
        self._clock = 0
        
        # Estatísticas globais.
        self.stats = {"acessos": 0, "hits": 0, "faults": 0, "substituicoes": 0}
        
        # Histórico de eventos (para a timeline navegável da interface).
        self.eventos: list[Evento] = []

    # ------------------------------------------------------------------ setup
    def registrar_processo(self, pid: int, tamanho: int) -> None:
        self.page_tables[pid] = PageTable(pid)
        self.backing[pid] = BackingStore(pid, tamanho)

    # -------------------------------------------------------------- tradução
    @staticmethod
    def _quebrar_endereco(va: int) -> tuple[int, int]:
        """Decompõe o endereço virtual em (número da página, deslocamento)."""
        pagina = va >> config.OFFSET_BITS
        offset = va & config.OFFSET_MASK
        return pagina, offset

    @staticmethod
    def _endereco_fisico(frame: int, offset: int) -> int:
        """Compõe o endereço físico a partir do frame e do offset."""
        return (frame << config.OFFSET_BITS) | offset

    @staticmethod
    def _trecho(dados: bytes, offset: int, n: int = 24) -> str:
        """Extrai um trecho legível do conteúdo a partir do offset."""
        bruto = dados[offset: offset + n]
        return bruto.decode("ascii", errors="replace")

    # ------------------------------------------------------------- principal
    def access(self, pid: int, va: int) -> Evento:
        """
        Processa um acesso de um processo a um endereço virtual.
        Esta é a "nova instrução" gerada pelo processador: a MMU a traduz e
        registra o evento com o conteúdo do processo no endereço resultante.
        """
        with self.lock:
            self._clock += 1
            instante = self._clock
            self.stats["acessos"] += 1

            pagina, offset = self._quebrar_endereco(va)
            tabela = self.page_tables[pid]
            entrada = tabela.get(pagina)

            carga_modo: Optional[str] = None
            despejo: Optional[Despejo] = None

            if entrada.valid:
                # --- Caso 1: página já está na memória principal (HIT) -------
                self.stats["hits"] += 1
                hit = True
                frame = entrada.frame
                tabela.tocar(pagina, instante)
                self.frames[frame].last_use = instante
            else:
                # --- Caso 2: falta de página (PAGE FAULT) --------------------
                self.stats["faults"] += 1
                hit = False
                frame, carga_modo, despejo = self._carregar_pagina(
                    pid, pagina, instante
                )
                tabela.tocar(pagina, instante)

            pa = self._endereco_fisico(frame, offset)
            conteudo = self._trecho(self.frames[frame].dados, offset)

            ev = Evento(
                seq=instante, pid=pid, va=va, pagina=pagina, offset=offset,
                hit=hit, frame=frame, pa=pa, conteudo=conteudo,
                carga_modo=carga_modo, despejo=despejo,
                frames=self._snapshot_frames(),
            )
            self.eventos.append(ev)
            return ev

    def _carregar_pagina(self, pid: int, pagina: int, instante: int) -> tuple[int, str, Optional[Despejo]]:
        """
        Carrega a página do backing store para a memória principal.
        Retorna (frame, modo, despejo). `modo` é "livre" ou "lru".
        Deve ser chamado já sob o lock.
        """
        despejo: Optional[Despejo] = None
        frame = self._frame_livre()
        if frame is not None:
            modo = "livre"
        else:
            frame, despejo = self._despejar_lru()
            modo = "lru"

        # Copia o bloco de 8 KB do arquivo (memória virtual) para o frame.
        dados = self.backing[pid].read_page(pagina)
        self.frames[frame] = Frame(
            ocupado=True, pid=pid, page=pagina, last_use=instante, dados=dados
        )
        # Atualiza a tabela de páginas do processo.
        self.page_tables[pid].mapear(pagina, frame, instante)
        return frame, modo, despejo

    def _frame_livre(self) -> Optional[int]:
        """Retorna o índice do primeiro frame livre, ou None se não houver."""
        for i, fr in enumerate(self.frames):
            if not fr.ocupado:
                return i
        return None

    # algoritmo LRU
    def _despejar_lru(self) -> tuple[int, Despejo]:
        """
        Escolhe a página VÍTIMA pelo algoritmo LRU: o frame cuja página foi
        usada há mais tempo (menor last_use). Invalida a página vítima na
        tabela de páginas do dono e libera o frame.
        Retorna (frame_liberado, descrição_do_despejo).
        """
        # Frame com o menor relógio de último uso = menos recentemente usado.
        vitima = min(range(config.N_FRAMES), key=lambda i: self.frames[i].last_use)
        fr = self.frames[vitima]
        despejo = Despejo(
            frame=vitima, vpid=fr.pid, vpagina=fr.page, last_use=fr.last_use
        )
        # Invalida a página despejada na tabela de páginas de seu processo.
        self.page_tables[fr.pid].invalidar(fr.page)
        self.frames[vitima] = Frame()  # frame agora livre
        self.stats["substituicoes"] += 1
        return vitima, despejo

    def _snapshot_frames(self) -> list[FrameSnap]:
        """Retrato imutável da tabela de frames no instante atual."""
        return [
            FrameSnap(f.ocupado, f.pid, f.page, f.last_use) for f in self.frames
        ]
