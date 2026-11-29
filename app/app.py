"""Interface Streamlit (I1-I7). Dono: Integrante 4. Ver BACKLOG.md.

Executar: streamlit run app/app.py
"""
import pandas as pd
import pydeck as pdk
import streamlit as st

from roteiro import dados
from roteiro.contratos import (
    ARQ_POIS,
    ATRIBUICAO_OSM,
    CATEGORIAS,
    COLUNAS_POIS,
    METODOS,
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


def configurar_cenario_na_barra(pois_df: pd.DataFrame) -> tuple[Cenario, str, int | None, bool]:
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
        "Método",
        list(METODOS),
        format_func=lambda m: ROTULOS_METODO.get(m, m),
    )
    semente = None
    if metodo != "guloso":
        semente = int(
            st.sidebar.number_input(
                "Semente aleatória",
                min_value=0,
                max_value=999999,
                value=100,
                step=1,
            )
        )
    else:
        st.sidebar.caption("A construção gulosa é determinística (não usa semente).")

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


def construir_mapa(
    pois_df: pd.DataFrame,
    cenario: Cenario,
    visitas: list[dict],
    usar_fundo: bool,
) -> pdk.Deck:
    """Monta o mapa pydeck com ponto de partida, POIs e linha do trajeto (ida + retorno)."""
    coords_por_id = {
        row["osm_id"]: (float(row["lon"]), float(row["lat"]))
        for _, row in pois_df.iterrows()
    }
    ordem_por_id = {v["osm_id"]: v["ordem"] for v in visitas}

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

    if visitas:
        caminho = (
            [[cenario.lon_partida, cenario.lat_partida]]
            + [list(coords_por_id[v["osm_id"]]) for v in visitas if v["osm_id"] in coords_por_id]
            + [[cenario.lon_partida, cenario.lat_partida]]
        )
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


def renderizar_resultado(
    resultado: dict,
    cenario: Cenario,
    pois_df: pd.DataFrame,
    usar_fundo: bool,
) -> None:
    """Exibe métricas, explicação, sequência de visitas e mapa do roteiro."""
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

    with col_mapa:
        st.subheader("Mapa do trajeto")
        st.pydeck_chart(construir_mapa(pois_df, cenario, visitas, usar_fundo), width="stretch")
        st.caption("Vermelho: partida/retorno · Azul: museus · Âmbar: atrações · Verde: parques · Cinza: não visitados.")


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
                resultado = otimizar(
                    cenario,
                    metodo,
                    semente=semente,
                    pois=pois_df,
                )
                st.session_state["ultimo_roteiro"] = (resultado, cenario)
            except EntradaInvalida as exc:
                st.session_state.pop("ultimo_roteiro", None)
                st.error(str(exc))
            except NotImplementedError:
                st.session_state.pop("ultimo_roteiro", None)
                st.warning(
                    f"O método '{ROTULOS_METODO.get(metodo, metodo)}' ainda está sendo integrado ao repositório."
                )

        if "ultimo_roteiro" in st.session_state:
            resultado_salvo, cenario_salvo = st.session_state["ultimo_roteiro"]
            renderizar_resultado(resultado_salvo, cenario_salvo, pois_df, usar_fundo)
        else:
            st.subheader("Mapa dos pontos disponíveis")
            st.pydeck_chart(construir_mapa(pois_df, cenario, [], usar_fundo), width="stretch")

    with aba_comparar:
        st.info("I4/I5: comparação dos três métodos no mesmo cenário e exportação em CSV/JSON.")

    with aba_historico:
        st.info("I6: histórico de execuções registradas em SQLite (`persistencia.py`).")


if __name__ == "__main__":
    main()
