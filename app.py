"""
Interface gráfica (Streamlit) do simulador de memória virtual / MMU.

Execute com:  streamlit run app.py
"""

import pandas as pd
import streamlit as st

import config
import simulacao

# Paleta de cores por processo (P0, P1, P2, ...).
CORES = ["#e74c3c", "#3498db", "#27ae60", "#f39c12", "#9b59b6", "#16a085"]


def cor_processo(pid: int) -> str:
    return CORES[pid % len(CORES)]


st.set_page_config(page_title="Simulador MMU / Memória Virtual", layout="wide")


# --------------------------------------------------------------- Sidebar
st.sidebar.title("⚙️ Configuração")
st.sidebar.caption("Substituição de páginas: **LRU**")

seed = st.sidebar.number_input("Semente (reprodutibilidade)", 0, 9999, 1)
acessos = st.sidebar.slider("Acessos por processo", 5, 80, 20)
n_processos = st.sidebar.slider("Nº de processos leves", 2, 6, 2)
atraso = st.sidebar.slider(
    "Atraso entre acessos (s) — intercala as threads", 0.0, 0.05, 0.0, 0.005
)

if st.sidebar.button("▶️ Rodar simulação", type="primary", width="stretch"):
    mmu, infos = simulacao.executar(
        seed=int(seed), acessos=int(acessos),
        n_processos=int(n_processos), atraso=float(atraso),
    )
    # Guarda os resultados em sessão para navegar sem re-executar as threads.
    st.session_state["eventos"] = mmu.eventos
    st.session_state["stats"] = mmu.stats
    st.session_state["infos"] = infos

st.sidebar.markdown("---")
st.sidebar.markdown(
    f"**Parâmetros do hardware**\n\n"
    f"- Memória virtual: 1 MB → **{config.N_PAGES} páginas**\n"
    f"- Memória física: 64 KB → **{config.N_FRAMES} frames**\n"
    f"- Página/frame: 8 KB ({config.OFFSET_BITS}-bit offset)"
)


# --------------------------------------------------------------- Cabeçalho
st.title("🧠 Simulador de Memória Virtual / MMU")
st.caption(
    "Tradução de endereços • Falta de página • Carregamento • Substituição LRU "
    "• Processos leves (threads)"
)

if "eventos" not in st.session_state:
    st.info(
        "Configure os parâmetros na barra lateral e clique em **Rodar simulação**. "
        "Depois use o slider para navegar a timeline passo a passo."
    )
    st.stop()

eventos = st.session_state["eventos"]
stats = st.session_state["stats"]
infos = st.session_state["infos"]
total = len(eventos)


# --------------------------------------------------------------- Timeline
st.subheader("⏱️ Timeline")
passo = st.slider("Passo (acesso nº)", 1, total, total)
ev = eventos[passo - 1]

# Métricas acumuladas até o passo atual.
ate = eventos[:passo]
hits = sum(1 for e in ate if e.hit)
faults = sum(1 for e in ate if not e.hit)
subs = sum(1 for e in ate if e.despejo is not None)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Acessos", passo)
c2.metric("Hits", hits)
c3.metric("Page faults", faults)
c4.metric("Substituições LRU", subs)
c5.metric("Taxa de acerto", f"{(hits / passo * 100):.0f}%")


# --------------------------------------------------------------- Memória principal
st.subheader("🗄️ Memória principal (8 frames de 8 KB)")

cols = st.columns(config.N_FRAMES)
for i, fr in enumerate(ev.frames):
    destaque = (i == ev.frame)  # frame tocado neste acesso
    despejado = ev.despejo is not None and ev.despejo.frame == i and not destaque
    with cols[i]:
        if fr.ocupado:
            cor = cor_processo(fr.pid)
            borda = "3px solid #111" if destaque else "1px solid #ccc"
            st.markdown(
                f"""
                <div style="background:{cor};border:{borda};border-radius:8px;
                            padding:10px 6px;text-align:center;color:white;">
                    <div style="font-size:0.75rem;opacity:0.85;">frame #{i}</div>
                    <div style="font-size:1.1rem;font-weight:700;">P{fr.pid}</div>
                    <div style="font-size:0.95rem;">pg {fr.page}</div>
                    <div style="font-size:0.7rem;opacity:0.85;">uso={fr.last_use}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div style="background:#f0f0f0;border:1px dashed #bbb;border-radius:8px;
                            padding:10px 6px;text-align:center;color:#888;">
                    <div style="font-size:0.75rem;">frame #{i}</div>
                    <div style="font-size:1.0rem;padding:8px 0;">&lt;livre&gt;</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        if destaque:
            st.caption("⬆️ acesso atual")
        elif despejado:
            st.caption("♻️ despejado (LRU)")


# --------------------------------------------------------------- Detalhe do acesso
st.subheader(f"🔎 Acesso #{passo} — Processo P{ev.pid}")

col_esq, col_dir = st.columns([1, 1])

with col_esq:
    st.markdown("**Tradução do endereço**")
    st.code(
        f"Endereço virtual : 0x{ev.va:05X}  ({ev.va})\n"
        f"  página = VA >> {config.OFFSET_BITS}      = {ev.pagina}\n"
        f"  offset = VA & 0x{config.OFFSET_MASK:X} = 0x{ev.offset:04X}\n"
        f"frame  = {ev.frame}\n"
        f"Endereço físico  = (frame << {config.OFFSET_BITS}) | offset = 0x{ev.pa:05X}",
        language="text",
    )

with col_dir:
    if ev.hit:
        st.success(f"✅ HIT — página {ev.pagina} já residente no frame #{ev.frame}")
    else:
        st.error(f"❌ PAGE FAULT — página {ev.pagina} não estava na memória")
        if ev.carga_modo == "livre":
            st.info(f"📥 Carregada no frame livre #{ev.frame} (tabela atualizada)")
        else:
            d = ev.despejo
            st.warning(
                f"♻️ Sem frames livres → **LRU** despejou o frame #{d.frame} "
                f"(vítima P{d.vpid}:pg{d.vpagina}, último uso={d.last_use}); "
                f"página {ev.pagina} carregada no frame #{ev.frame}."
            )
    st.markdown("**Conteúdo acessado (do backing store):**")
    st.code(ev.conteudo, language="text")


# --------------------------------------------------------------- Tabela de páginas
st.subheader("📋 Tabela de páginas (páginas residentes por processo)")
st.caption("Reconstruída a partir do estado da memória principal neste passo.")

residentes = {pid: [] for pid, _ in infos}
for i, fr in enumerate(ev.frames):
    if fr.ocupado:
        residentes[fr.pid].append((fr.page, i, fr.last_use))

pcols = st.columns(len(infos))
for (pid, tamanho), pc in zip(infos, pcols):
    with pc:
        n_pag = (tamanho + config.PAGE_SIZE - 1) // config.PAGE_SIZE
        st.markdown(
            f"<span style='color:{cor_processo(pid)};font-weight:700;'>"
            f"P{pid}</span> — {n_pag} páginas",
            unsafe_allow_html=True,
        )
        linhas = residentes[pid]
        if linhas:
            df = pd.DataFrame(
                sorted(linhas), columns=["página", "frame", "último uso"]
            )
            st.dataframe(df, hide_index=True, width="stretch")
        else:
            st.caption("nenhuma página residente")


# --------------------------------------------------------------- Log de acessos
st.subheader("📜 Log de acessos")

log = pd.DataFrame(
    [
        {
            "#": e.seq,
            "proc": f"P{e.pid}",
            "VA": f"0x{e.va:05X}",
            "pág": e.pagina,
            "resultado": "HIT" if e.hit else "FAULT",
            "frame": e.frame,
            "PA": f"0x{e.pa:05X}",
            "LRU": f"despeja #{e.despejo.frame}" if e.despejo else "",
        }
        for e in eventos
    ]
)
st.dataframe(log, hide_index=True, width="stretch", height=340)
