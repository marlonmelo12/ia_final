"""Interface Streamlit (I1-I7). Dono: Integrante 4. Ver BACKLOG.md.

Executar: streamlit run app/app.py
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import pydeck as pdk
import streamlit as st

from roteiro import dados, persistencia
from roteiro.contratos import (
    ARQ_POIS,
    ATRIBUICAO_OSM,
    CATEGORIAS,
    COLUNAS_POIS,
    COLUNAS_ROTEIRO,
    MAX_AVALIACOES,
    METODOS,
    PARAMS_SUBIDA,
    PARAMS_TEMPERA,
    PREFERENCIA_MAX,
    PREFERENCIA_MIN,
    EntradaInvalida,
)
from roteiro.otimizar import otimizar
from roteiro.problema import Cenario

PARTIDA_PADRAO = (-3.7275, -38.5275)  # Praça do Ferreira

ROTULOS_CATEGORIA = {
    "museum": "Museu",
    "attraction": "Atração",
    "park": "Parque",
}

ROTULOS_METODO = {
    "guloso": "Construção gulosa (referência)",
    "subida_reinicios": "Subida de encosta com reinícios",
    "tempera": "Têmpera simulada",
}

CORES_CATEGORIA = {
    "museum": [37, 99, 235, 220],
    "attraction": [217, 119, 6, 220],
    "park": [22, 163, 74, 220],
}

CORES_METODO = {
    "guloso": [37, 99, 235, 220],
    "subida_reinicios": [147, 51, 234, 220],
    "tempera": [16, 185, 129, 220],
}

# Locais fictícios usados somente enquanto data/pois.csv (D3) não estiver disponível.
POIS_DEMONSTRACAO = [
    {"osm_id": "demo/1", "nome": "Museu do Ceará (demo)", "categoria": "museum", "lat": -3.7262, "lon": -38.5267},
    {"osm_id": "demo/2", "nome": "Centro Dragão do Mar (demo)", "categoria": "museum", "lat": -3.7218, "lon": -38.5205},
    {"osm_id": "demo/3", "nome": "Theatro José de Alencar (demo)", "categoria": "attraction", "lat": -3.7289, "lon": -38.5322},
    {"osm_id": "demo/4", "nome": "Catedral Metropolitana (demo)", "categoria": "attraction", "lat": -3.7244, "lon": -38.5245},
    {"osm_id": "demo/5", "nome": "Passeio Público (demo)", "categoria": "park", "lat": -3.7229, "lon": -38.5290},
    {"osm_id": "demo/6", "nome": "Parque da Liberdade (demo)", "categoria": "park", "lat": -3.7336, "lon": -38.5249},
]


@st.cache_data
def _ler_csv_pois(caminho_str: str) -> pd.DataFrame:
    return pd.read_csv(caminho_str)


def carregar_locais() -> tuple[pd.DataFrame, bool]:
    """Carrega os POIs reais (`dados.carregar_pois()` / `data/pois.csv`) ou fallback fictício."""
    try:
        df = dados.carregar_pois()
        return df[COLUNAS_POIS], False
    except (NotImplementedError, FileNotFoundError):
        if ARQ_POIS.exists():
            df = _ler_csv_pois(str(ARQ_POIS))
            return df[COLUNAS_POIS], False
        return pd.DataFrame(POIS_DEMONSTRACAO, columns=COLUNAS_POIS), True


def configurar_cenario_na_barra(pois_df: pd.DataFrame) -> tuple[Cenario, str, int, bool]:
    """Renderiza os controles de entrada na barra lateral e devolve cenário, método, semente e modo de mapa."""
    st.sidebar.header("Configurar cenário")

    modo_partida = st.sidebar.radio(
        "Ponto de partida",
        ["Local da lista", "Latitude / longitude"],
        horizontal=True,
    )
    if modo_partida == "Local da lista":
        opcoes = {
            f"{row['nome']} ({ROTULOS_CATEGORIA.get(row['categoria'], row['categoria'])})": (
                float(row["lat"]),
                float(row["lon"]),
            )
            for _, row in pois_df.iterrows()
        }
        escolhido = st.sidebar.selectbox("Local inicial", list(opcoes.keys()))
        lat_partida, lon_partida = opcoes[escolhido]
        st.sidebar.caption(f"Coordenadas: {lat_partida:.5f}, {lon_partida:.5f}")
    else:
        col_lat, col_lon = st.sidebar.columns(2)
        lat_partida = col_lat.number_input("Latitude", value=PARTIDA_PADRAO[0], format="%.5f", step=0.001)
        lon_partida = col_lon.number_input("Longitude", value=PARTIDA_PADRAO[1], format="%.5f", step=0.001)

    orcamento_min = st.sidebar.number_input(
        "Tempo disponível (min)",
        min_value=0.0,
        max_value=1440.0,
        value=180.0,
        step=30.0,
        help="Orçamentos padrão do experimento: 120, 180 ou 240 minutos.",
    )

    st.sidebar.subheader("Preferências por categoria (1 a 5)")
    preferencias = {
        cat: st.sidebar.slider(
            ROTULOS_CATEGORIA.get(cat, cat),
            min_value=PREFERENCIA_MIN,
            max_value=PREFERENCIA_MAX,
            value=3,
        )
        for cat in CATEGORIAS
    }

    st.sidebar.subheader("Método de otimização")
    metodo = st.sidebar.selectbox(
        "Método (aba Montar roteiro)",
        list(METODOS),
        format_func=lambda m: ROTULOS_METODO.get(m, m),
    )
    semente = int(
        st.sidebar.number_input(
            "Semente aleatória",
            min_value=0,
            max_value=999999,
            value=100,
            step=1,
            help="Usada na subida de encosta, na têmpera simulada e na comparação dos métodos.",
        )
    )

    usar_fundo_mapa = st.sidebar.checkbox(
        "Fundo de mapa (requer internet)",
        value=True,
        help="Desmarque em ambiente offline para exibir apenas os pontos e o trajeto.",
    )

    cenario = Cenario(
        lat_partida=float(lat_partida),
        lon_partida=float(lon_partida),
        orcamento_min=float(orcamento_min),
        preferencias=preferencias,
    )
    return cenario, metodo, semente, usar_fundo_mapa


def roteiro_para_csv(
    resultado: dict,
    cenario: Cenario,
    metodo: str,
    semente: int | None,
) -> bytes:
    """Exporta o roteiro (COLUNAS_ROTEIRO) acompanhado das informações do cenário em CSV UTF-8."""
    colunas_cenario = [
        "metodo",
        "semente",
        "lat_partida",
        "lon_partida",
        "orcamento_min",
        *[f"pref_{c}" for c in CATEGORIAS],
    ]
    colunas = COLUNAS_ROTEIRO + colunas_cenario
    meta = {
        "metodo": metodo,
        "semente": "" if metodo == "guloso" or semente is None else semente,
        "lat_partida": cenario.lat_partida,
        "lon_partida": cenario.lon_partida,
        "orcamento_min": cenario.orcamento_min,
        **{f"pref_{c}": cenario.preferencias[c] for c in CATEGORIAS},
    }
    if resultado["visitas"]:
        linhas = [{**{col: v[col] for col in COLUNAS_ROTEIRO}, **meta} for v in resultado["visitas"]]
    else:
        # Preserva os parâmetros do cenário em uma linha sem visita quando o roteiro é vazio (I5/A3).
        linhas = [{**{col: "" for col in COLUNAS_ROTEIRO}, **meta}]
    df = pd.DataFrame(linhas, columns=colunas)
    return df.to_csv(index=False).encode("utf-8-sig")


def roteiro_para_json(
    resultado: dict,
    cenario: Cenario,
    metodo: str,
    semente: int | None,
) -> bytes:
    """Exporta cenário, resumo da execução e visitas em JSON formatado."""
    payload = {
        "cenario": {
            "lat_partida": cenario.lat_partida,
            "lon_partida": cenario.lon_partida,
            "orcamento_min": cenario.orcamento_min,
            "preferencias": dict(cenario.preferencias),
        },
        "metodo": metodo,
        "semente": None if metodo == "guloso" else semente,
        "resumo": {
            "utilidade": resultado["utilidade"],
            "tempo_total_min": resultado["tempo_total_min"],
            "retorno_min": resultado["retorno_min"],
            "viavel": resultado["viavel"],
            "avaliacoes": resultado["avaliacoes"],
            "tempo_execucao_s": resultado["tempo_execucao_s"],
            "explicacao": resultado["explicacao"],
        },
        "visitas": resultado["visitas"],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def _camadas_base_mapa(
    pois_df: pd.DataFrame,
    cenario: Cenario,
    ordem_por_id: dict | None = None,
) -> tuple[list[pdk.Layer], dict[str, tuple[float, float]]]:
    """Cria camadas base de POIs e ponto de partida para uso no pydeck."""
    coords_por_id = {
        row["osm_id"]: (float(row["lon"]), float(row["lat"]))
        for _, row in pois_df.iterrows()
    }
    ordem_por_id = ordem_por_id or {}

    pontos_pois = []
    for _, row in pois_df.iterrows():
        oid = row["osm_id"]
        ordem = ordem_por_id.get(oid)
        cat = row["categoria"]
        visitado = ordem is not None
        pontos_pois.append(
            {
                "lon": float(row["lon"]),
                "lat": float(row["lat"]),
                "titulo": f"#{ordem} — {row['nome']}" if visitado else row["nome"],
                "detalhe": f"{ROTULOS_CATEGORIA.get(cat, cat)}" + (" (no roteiro)" if visitado else " (não visitado)"),
                "cor": CORES_CATEGORIA.get(cat, [59, 130, 246, 220]) if visitado else [148, 163, 184, 150],
                "raio": 110 if visitado else 65,
            }
        )

    ponto_partida = [
        {
            "lon": cenario.lon_partida,
            "lat": cenario.lat_partida,
            "titulo": "Ponto de partida / retorno",
            "detalhe": f"({cenario.lat_partida:.5f}, {cenario.lon_partida:.5f})",
            "cor": [220, 38, 38, 240],
            "raio": 135,
        }
    ]

    camadas = [
        pdk.Layer(
            "ScatterplotLayer",
            data=pontos_pois,
            get_position="[lon, lat]",
            get_fill_color="cor",
            get_radius="raio",
            radius_min_pixels=5,
            radius_max_pixels=14,
            pickable=True,
        ),
        pdk.Layer(
            "ScatterplotLayer",
            data=ponto_partida,
            get_position="[lon, lat]",
            get_fill_color="cor",
            get_radius="raio",
            radius_min_pixels=7,
            radius_max_pixels=16,
            pickable=True,
        ),
    ]
    return camadas, coords_por_id


def _caminho_fechado(cenario: Cenario, visitas: list[dict], coords_por_id: dict) -> list[list[float]]:
    return (
        [[cenario.lon_partida, cenario.lat_partida]]
        + [list(coords_por_id[v["osm_id"]]) for v in visitas if v["osm_id"] in coords_por_id]
        + [[cenario.lon_partida, cenario.lat_partida]]
    )


def construir_mapa(
    pois_df: pd.DataFrame,
    cenario: Cenario,
    visitas: list[dict],
    usar_fundo: bool,
) -> pdk.Deck:
    """Monta o mapa pydeck com ponto de partida, POIs e linha do trajeto (ida + retorno)."""
    ordem_por_id = {v["osm_id"]: v["ordem"] for v in visitas}
    camadas, coords_por_id = _camadas_base_mapa(pois_df, cenario, ordem_por_id)

    if visitas:
        caminho = _caminho_fechado(cenario, visitas, coords_por_id)
        camadas.insert(
            0,
            pdk.Layer(
                "PathLayer",
                data=[{"path": caminho, "titulo": "Trajeto do roteiro", "detalhe": f"{len(visitas)} parada(s)"}],
                get_path="path",
                get_color=[37, 99, 235, 220],
                width_min_pixels=3,
                pickable=True,
            ),
        )

    view_state = pdk.ViewState(
        latitude=cenario.lat_partida,
        longitude=cenario.lon_partida,
        zoom=13.5,
        pitch=0,
    )
    return pdk.Deck(
        layers=camadas,
        initial_view_state=view_state,
        map_style="light" if usar_fundo else None,
        tooltip={"html": "<b>{titulo}</b><br/>{detalhe}"},
    )


def construir_mapa_comparacao(
    pois_df: pd.DataFrame,
    cenario: Cenario,
    resultados_por_metodo: dict[str, dict],
    usar_fundo: bool,
) -> pdk.Deck:
    """Exibe os roteiros de todos os métodos executados no mesmo mapa com cores distintas."""
    visitados_geral: dict[str, int] = {}
    for res in resultados_por_metodo.values():
        for v in res["visitas"]:
            visitados_geral.setdefault(v["osm_id"], v["ordem"])

    camadas, coords_por_id = _camadas_base_mapa(pois_df, cenario, visitados_geral)

    caminhos = []
    for metodo, res in resultados_por_metodo.items():
        if not res["visitas"]:
            continue
        caminhos.append(
            {
                "path": _caminho_fechado(cenario, res["visitas"], coords_por_id),
                "cor": CORES_METODO.get(metodo, [37, 99, 235, 220]),
                "titulo": ROTULOS_METODO.get(metodo, metodo),
                "detalhe": f"Utilidade {res['utilidade']:.0f} · {res['tempo_total_min']:.1f} min",
            }
        )

    if caminhos:
        camadas.insert(
            0,
            pdk.Layer(
                "PathLayer",
                data=caminhos,
                get_path="path",
                get_color="cor",
                width_min_pixels=3,
                pickable=True,
            ),
        )

    view_state = pdk.ViewState(
        latitude=cenario.lat_partida,
        longitude=cenario.lon_partida,
        zoom=13.5,
        pitch=0,
    )
    return pdk.Deck(
        layers=camadas,
        initial_view_state=view_state,
        map_style="light" if usar_fundo else None,
        tooltip={"html": "<b>{titulo}</b><br/>{detalhe}"},
    )


def renderizar_botoes_exportacao(
    resultado: dict,
    cenario: Cenario,
    metodo: str,
    semente: int | None,
    prefixo_chave: str,
) -> None:
    """Renderiza botões de download em CSV (COLUNAS_ROTEIRO + cenário) e JSON (I5)."""
    col_csv, col_json = st.columns(2)
    col_csv.download_button(
        label="Exportar CSV (COLUNAS_ROTEIRO)",
        data=roteiro_para_csv(resultado, cenario, metodo, semente),
        file_name=f"roteiro_{metodo}.csv",
        mime="text/csv",
        key=f"{prefixo_chave}_csv",
    )
    col_json.download_button(
        label="Exportar JSON (roteiro + cenário)",
        data=roteiro_para_json(resultado, cenario, metodo, semente),
        file_name=f"roteiro_{metodo}.json",
        mime="application/json",
        key=f"{prefixo_chave}_json",
    )


def renderizar_resultado(
    resultado: dict,
    cenario: Cenario,
    metodo: str,
    semente: int | None,
    pois_df: pd.DataFrame,
    usar_fundo: bool,
) -> None:
    """Exibe métricas, explicação, sequência de visitas, exportação e mapa do roteiro."""
    visitas = resultado["visitas"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Visitas", len(visitas))
    m2.metric("Utilidade total", f"{resultado['utilidade']:.0f}")
    m3.metric("Tempo estimado", f"{resultado['tempo_total_min']:.1f} min")
    m4.metric("Retorno à partida", f"{resultado['retorno_min']:.1f} min")

    if not visitas:
        st.warning(resultado["explicacao"])
    else:
        st.success(resultado["explicacao"])

    col_tabela, col_mapa = st.columns([1.15, 1.0], gap="large")
    with col_tabela:
        st.subheader("Sequência de visitas")
        if visitas:
            tabela = pd.DataFrame(visitas).assign(
                categoria=lambda df: df["categoria"].map(lambda c: ROTULOS_CATEGORIA.get(c, c)),
                deslocamento_min=lambda df: df["deslocamento_min"].round(1),
                chegada_min=lambda df: df["chegada_min"].round(1),
                saida_min=lambda df: df["saida_min"].round(1),
            )[["ordem", "nome", "categoria", "preferencia", "deslocamento_min", "chegada_min", "saida_min"]]
            tabela.columns = [
                "Ordem",
                "Local",
                "Categoria",
                "Preferência",
                "Desloc. (min)",
                "Chegada (min)",
                "Saída (min)",
            ]
            st.dataframe(tabela, hide_index=True, width="stretch")
            st.caption(
                f"Retorno ao ponto de partida: +{resultado['retorno_min']:.1f} min "
                f"(chegada final em {resultado['tempo_total_min']:.1f} min de {cenario.orcamento_min:.0f} min)."
            )
        else:
            st.info("Nenhuma visita coube no orçamento informado.")

        st.subheader("Exportar roteiro")
        renderizar_botoes_exportacao(resultado, cenario, metodo, semente, prefixo_chave="aba_roteiro")

    with col_mapa:
        st.subheader("Mapa do trajeto")
        st.pydeck_chart(construir_mapa(pois_df, cenario, visitas, usar_fundo), width="stretch")
        st.caption("Vermelho: partida/retorno · Azul: museus · Âmbar: atrações · Verde: parques · Cinza: não visitados.")


def resumir_vencedor(resultados_por_metodo: dict[str, dict]) -> tuple[str | None, str]:
    """Determina qual método venceu (entre os viáveis executados) e por quanto."""
    viaveis = [
        (metodo, res)
        for metodo, res in resultados_por_metodo.items()
        if res["viavel"] and res["visitas"]
    ]
    if not viaveis:
        if resultados_por_metodo:
            primeiro = next(iter(resultados_por_metodo.values()))
            return None, primeiro["explicacao"]
        return None, "Nenhum método executado produziu roteiro viável."

    ordenados = sorted(
        viaveis,
        key=lambda item: (-item[1]["utilidade"], item[1]["tempo_total_min"], item[1]["avaliacoes"]),
    )
    vencedor, res_v = ordenados[0]
    nome_v = ROTULOS_METODO.get(vencedor, vencedor)

    if len(ordenados) == 1:
        return vencedor, (
            f"Único método executado com solução: **{nome_v}** "
            f"(utilidade {res_v['utilidade']:.0f}, {res_v['tempo_total_min']:.1f} min)."
        )

    segundo, res_s = ordenados[1]
    nome_s = ROTULOS_METODO.get(segundo, segundo)
    diff_util = res_v["utilidade"] - res_s["utilidade"]
    if diff_util > 1e-9:
        return vencedor, (
            f"Vencedor: **{nome_v}** com utilidade **{res_v['utilidade']:.0f}** "
            f"(**+{diff_util:.0f}** ponto(s) sobre {nome_s}, que obteve {res_s['utilidade']:.0f})."
        )

    diff_tempo = res_s["tempo_total_min"] - res_v["tempo_total_min"]
    if diff_tempo > 1e-6:
        return vencedor, (
            f"Empate em utilidade máxima (**{res_v['utilidade']:.0f}**) entre **{nome_v}** e **{nome_s}**; "
            f"{nome_v} completou em {res_v['tempo_total_min']:.1f} min "
            f"({diff_tempo:.1f} min mais rápido que {nome_s})."
        )

    if res_v["avaliacoes"] < res_s["avaliacoes"]:
        return vencedor, (
            f"Empate em utilidade (**{res_v['utilidade']:.0f}**) e tempo (**{res_v['tempo_total_min']:.1f} min**); "
            f"**{nome_v}** venceu no desempate por avaliações "
            f"({res_v['avaliacoes']} contra {res_s['avaliacoes']} de {nome_s})."
        )

    empatados = [
        f"**{ROTULOS_METODO.get(m, m)}**"
        for m, r in ordenados
        if abs(r["utilidade"] - res_v["utilidade"]) <= 1e-9
        and abs(r["tempo_total_min"] - res_v["tempo_total_min"]) <= 1e-6
        and r["avaliacoes"] == res_v["avaliacoes"]
    ]
    nomes_empatados = ", ".join(empatados[:-1]) + f" e {empatados[-1]}" if len(empatados) > 1 else empatados[0]
    return vencedor, (
        f"Empate completo entre {nomes_empatados}: "
        f"utilidade **{res_v['utilidade']:.0f}**, tempo **{res_v['tempo_total_min']:.1f} min** "
        f"e **{res_v['avaliacoes']}** avaliações."
    )


def renderizar_aba_comparacao(
    cenario: Cenario,
    semente: int,
    pois_df: pd.DataFrame,
    usar_fundo: bool,
) -> None:
    """Renderiza a aba de comparação dos três métodos no mesmo cenário (I4)."""
    if st.button("Comparar os 3 métodos", type="primary"):
        executados: dict[str, dict] = {}
        pendentes: list[str] = []
        erro_entrada = None

        for metodo in METODOS:
            try:
                semente_metodo = None if metodo == "guloso" else semente
                res_metodo = otimizar(
                    cenario,
                    metodo,
                    semente=semente_metodo,
                    pois=pois_df,
                )
                executados[metodo] = res_metodo
                registrar_execucao_no_banco(cenario, metodo, semente_metodo, res_metodo)
            except EntradaInvalida as exc:
                erro_entrada = str(exc)
                break
            except NotImplementedError:
                pendentes.append(metodo)

        if erro_entrada is not None:
            st.session_state.pop("ultima_comparacao", None)
            st.error(erro_entrada)
        else:
            st.session_state["ultima_comparacao"] = (executados, pendentes, cenario, semente)

    if "ultima_comparacao" not in st.session_state:
        st.info("Configure o cenário na barra lateral e clique em **Comparar os 3 métodos**.")
        return

    executados, pendentes, cen_salvo, sem_salva = st.session_state["ultima_comparacao"]
    if pendentes:
        nomes_pend = ", ".join(ROTULOS_METODO.get(m, m) for m in pendentes)
        st.warning(f"Método(s) ainda em integração no repositório: {nomes_pend}.")

    vencedor, resumo = resumir_vencedor(executados)
    if vencedor is not None:
        st.success(resumo)
    else:
        st.warning(resumo)

    linhas = []
    for metodo in METODOS:
        if metodo in executados:
            res = executados[metodo]
            linhas.append(
                {
                    "Método": ROTULOS_METODO.get(metodo, metodo),
                    "Status": "Concluído",
                    "Visitas": len(res["visitas"]),
                    "Utilidade": round(res["utilidade"], 1),
                    "Tempo total (min)": round(res["tempo_total_min"], 1),
                    "Retorno (min)": round(res["retorno_min"], 1),
                    "Viável": "Sim" if res["viavel"] else "Não",
                    "Avaliações": res["avaliacoes"],
                    "Execução (ms)": round(res["tempo_execucao_s"] * 1000, 2),
                }
            )
        else:
            linhas.append(
                {
                    "Método": ROTULOS_METODO.get(metodo, metodo),
                    "Status": "Pendente",
                    "Visitas": 0,
                    "Utilidade": None,
                    "Tempo total (min)": None,
                    "Retorno (min)": None,
                    "Viável": "—",
                    "Avaliações": None,
                    "Execução (ms)": None,
                }
            )

    st.subheader("Tabela comparativa")
    st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")

    st.subheader("Roteiros no mapa")
    st.pydeck_chart(
        construir_mapa_comparacao(pois_df, cen_salvo, executados, usar_fundo),
        width="stretch",
    )
    st.caption(
        "Trajetos — Azul: Construção gulosa · Roxo: Subida de encosta · Esmeralda: Têmpera simulada · "
        "Ponto vermelho: partida/retorno."
    )

    if vencedor is not None:
        st.subheader(f"Exportar melhor roteiro ({ROTULOS_METODO.get(vencedor, vencedor)})")
        renderizar_botoes_exportacao(
            executados[vencedor],
            cen_salvo,
            vencedor,
            sem_salva,
            prefixo_chave="aba_comparar",
        )


def parametros_do_metodo(metodo: str) -> dict:
    """Devolve os parâmetros efetivos do método para registro no histórico (I6)."""
    if metodo == "subida_reinicios":
        return {**PARAMS_SUBIDA, "max_avaliacoes": MAX_AVALIACOES}
    if metodo == "tempera":
        return {**PARAMS_TEMPERA, "max_avaliacoes": MAX_AVALIACOES}
    return {}


def registrar_execucao_no_banco(
    cenario: Cenario,
    metodo: str,
    semente: int | None,
    resultado: dict,
) -> int:
    """Grava entrada, parâmetros e resposta integral no SQLite via `persistencia.py`."""
    entrada = {
        "cenario": {
            "lat_partida": cenario.lat_partida,
            "lon_partida": cenario.lon_partida,
            "orcamento_min": cenario.orcamento_min,
            "preferencias": dict(cenario.preferencias),
        },
        "metodo": metodo,
        "semente": None if metodo == "guloso" else semente,
    }
    return persistencia.salvar_execucao(entrada, parametros_do_metodo(metodo), resultado)


def exportar_historico_json_bytes() -> bytes:
    """Usa `persistencia.exportar_execucoes()` para gerar o JSON completo do histórico."""
    with TemporaryDirectory() as pasta:
        destino = Path(pasta) / "historico_execucoes.json"
        persistencia.exportar_execucoes(destino)
        return destino.read_bytes()


def renderizar_aba_historico() -> None:
    """Consulta e exporta execuções gravadas em SQLite via `persistencia.py` (I6)."""
    registros = persistencia.listar_execucoes()
    if not registros:
        st.info("Nenhuma execução registrada no histórico ainda. Monte um roteiro ou compare métodos para gravar.")
        return

    col_info, col_export = st.columns([2.2, 1.0])
    col_info.caption(f"{len(registros)} execução(ões) registrada(s) no banco local.")
    col_export.download_button(
        label="Exportar histórico completo (JSON)",
        data=exportar_historico_json_bytes(),
        file_name="historico_execucoes.json",
        mime="application/json",
        key="historico_json",
    )

    linhas = []
    opcoes = {}
    for reg in registros:
        ent = reg["entrada"]
        cen = ent["cenario"]
        res = reg["resultado"]
        metodo = ent["metodo"]
        nome_met = ROTULOS_METODO.get(metodo, metodo)
        linhas.append(
            {
                "ID": reg["id"],
                "Data/Hora (UTC)": reg["data_hora"][:19].replace("T", " "),
                "Método": nome_met,
                "Semente": "—" if ent.get("semente") is None else ent["semente"],
                "Orçamento (min)": cen["orcamento_min"],
                "Visitas": len(res["visitas"]),
                "Utilidade": round(res["utilidade"], 1),
                "Tempo (min)": round(res["tempo_total_min"], 1),
                "Avaliações": res["avaliacoes"],
                "Viável": "Sim" if res["viavel"] else "Não",
            }
        )
        opcoes[
            f"#{reg['id']} — {nome_met} | utilidade {res['utilidade']:.0f} | "
            f"{len(res['visitas'])} visita(s) | {reg['data_hora'][:19].replace('T', ' ')}"
        ] = reg

    st.dataframe(pd.DataFrame(linhas), hide_index=True, width="stretch")

    escolhido = st.selectbox("Inspecionar execução", list(opcoes.keys()))
    reg_sel = opcoes[escolhido]
    ent_sel = reg_sel["entrada"]
    cen_sel = ent_sel["cenario"]
    res_sel = reg_sel["resultado"]

    st.write(res_sel["explicacao"])
    det1, det2 = st.columns(2)
    det1.json({"cenario": cen_sel, "metodo": ent_sel["metodo"], "semente": ent_sel.get("semente"), "parametros": reg_sel["parametros"]})
    if res_sel["visitas"]:
        df_vis = pd.DataFrame(res_sel["visitas"])[COLUNAS_ROTEIRO]
        det2.dataframe(df_vis, hide_index=True, width="stretch")
    else:
        det2.info("Execução sem visitas (orçamento insuficiente).")


def main() -> None:
    st.set_page_config(page_title="Otimizador de roteiros turísticos", layout="wide")
    st.title("Otimizador de roteiros turísticos — Fortaleza")
    st.caption(
        "Protótipo acadêmico. Visita de 30 min e deslocamento a 4 km/h em linha reta são hipóteses, "
        f"não tempos reais de caminhada. Dados: {ATRIBUICAO_OSM}."
    )

    pois_df, usando_demo = carregar_locais()
    if usando_demo:
        st.info(
            "Exibindo 6 locais fictícios de demonstração porque `data/pois.csv` ainda não está disponível; "
            "assim que o item D3 for integrado, os 20 locais reais serão carregados automaticamente."
        )

    cenario, metodo, semente, usar_fundo = configurar_cenario_na_barra(pois_df)

    aba_roteiro, aba_comparar, aba_historico = st.tabs(
        ["Montar roteiro", "Comparar métodos", "Histórico"]
    )

    with aba_roteiro:
        if st.button("Montar roteiro", type="primary"):
            try:
                semente_exec = None if metodo == "guloso" else semente
                resultado = otimizar(
                    cenario,
                    metodo,
                    semente=semente_exec,
                    pois=pois_df,
                )
                registrar_execucao_no_banco(cenario, metodo, semente_exec, resultado)
                st.session_state["ultimo_roteiro"] = (resultado, cenario, metodo, semente)
            except EntradaInvalida as exc:
                st.session_state.pop("ultimo_roteiro", None)
                st.error(str(exc))
            except NotImplementedError:
                st.session_state.pop("ultimo_roteiro", None)
                st.warning(
                    f"O método '{ROTULOS_METODO.get(metodo, metodo)}' ainda está sendo integrado ao repositório."
                )

        if "ultimo_roteiro" in st.session_state:
            res_salvo, cen_salvo, met_salvo, sem_salva = st.session_state["ultimo_roteiro"]
            renderizar_resultado(res_salvo, cen_salvo, met_salvo, sem_salva, pois_df, usar_fundo)
        else:
            st.subheader("Mapa dos pontos disponíveis")
            st.pydeck_chart(construir_mapa(pois_df, cenario, [], usar_fundo), width="stretch")

    with aba_comparar:
        renderizar_aba_comparacao(cenario, semente, pois_df, usar_fundo)

    with aba_historico:
        renderizar_aba_historico()


if __name__ == "__main__":
    main()
