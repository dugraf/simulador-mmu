# Simulador de Memória Virtual / MMU

Trabalho GB — **Sistemas Operacionais: Análise e Aplicações** (Unisinos, 2026/01)

Integrante: Eduardo Rodrigues Graf

Vídeo de apresentação: [assistir no Google Drive](https://drive.google.com/file/d/1mYgtBtlsoQaMfZiyoG7gdxCmG5A8o6Ac/view?usp=drive_link)

Simulador de paginação por demanda que implementa a tradução de endereços por
uma **MMU**, a **detecção e o tratamento de falta de página** (*page fault*) e a
**substituição de páginas** pelo algoritmo **LRU** (*Least Recently Used*), com
**múltiplos processos leves** (threads) concorrendo pela memória principal.

---

## 1. Modelo do hardware fictício

| Grandeza            | Valor          | Bits                | Derivado          |
|---------------------|----------------|---------------------|-------------------|
| Memória virtual     | 1 MB           | 20 bits de endereço | **128 páginas**   |
| Memória principal   | 64 KB          | 16 bits de endereço | **8 frames**      |
| Página / frame      | 8 KB           | 13 bits de offset   | —                 |

Como há **128 páginas disputando apenas 8 frames** entre 2+ processos, faltas de
página e substituição LRU ocorrem de forma garantida e visível.

---

## 2. Fluxo do simulador

```mermaid
flowchart TD
    A["Processo (thread)"] --> B["Endereço Virtual"]
    B --> C["MMU: consulta tabela de páginas e traduz"]
    C --> D{"Página presente?"}
    D -->|Sim| H["Apresenta conteúdo (HIT)"]
    D -->|Não| F(["Falta de Página"])
    F --> G{"Frame livre?"}
    G -->|Sim| L["Carrega no 1º frame livre<br/>atualiza tabela de páginas"]
    G -->|Não| S["LRU escolhe vítima<br/>despeja e reaproveita o frame"]
    L --> H
    S --> L2["Carrega página<br/>atualiza tabela"] --> H
```

---

## 3. Arquitetura

| Arquivo            | Responsabilidade                                                    |
|--------------------|--------------------------------------------------------------------|
| `config.py`        | Constantes do enunciado (tamanhos, máscaras, bits) e derivados.    |
| `backing_store.py` | Memória virtual de cada processo como **arquivo** em `data/`.      |
| `page_table.py`    | **Tabela de páginas** por processo (mapeamento página → frame).    |
| `evento.py`        | Modelo de **evento** emitido pela MMU (desacopla lógica/visual).   |
| `mmu.py`           | **Núcleo**: tradução, *page fault*, carga e **substituição LRU**.  |
| `process.py`       | **Processo leve** (thread) que gera acessos a endereços virtuais.  |
| `simulacao.py`     | Orquestração: cria a MMU + threads e roda a simulação.             |
| `app.py`           | Interface gráfica **Streamlit** (timeline navegável).             |

A MMU é compartilhada pelas threads; todo o caminho de acesso roda sob um
`threading.Lock` (mutex).

---

## 4. Como executar

A interface é gráfica (**Streamlit**). A forma mais simples sem precisar de nada
instalado além do **Docker** é via Docker Compose.

### 4.1. Com Docker

```bash
cd simulador-memoria-virtual
docker compose up --build
```

Abra **http://localhost:8501**. Ajuste os parâmetros na barra lateral, clique em
**Rodar simulação** e use o **slider** para navegar a timeline passo a passo:
memória principal (8 frames coloridos por processo), detalhe do acesso
(tradução VA→PA, HIT/FAULT, carga, despejo LRU), tabela de páginas, métricas e
log completo.

### 4.2. Sem Docker

```bash
pip install -r requirements.txt
streamlit run app.py
```

Parâmetros ajustáveis na barra lateral: semente (reprodutibilidade), nº de
acessos por processo, nº de processos leves (≥ 2) e atraso entre acessos
(intercala as threads).
