"""Obtenção e preparação dos pontos de interesse do OpenStreetMap (D2-D4).

Dono: Integrante 1. Ver BACKLOG.md.
"""
import pandas as pd

from roteiro.contratos import (
    ARQ_OSM_BRUTO, ARQ_POIS, CATEGORIAS, COLUNAS_POIS, LOCALIDADE, N_LOCAIS, RAIZ, TAGS_OSM,
)
from roteiro.problema import haversine_km

# Decisão 1: centro fixo (Praça do Ferreira) e mínimo de locais por categoria
CENTRO = (-3.7275, -38.5275)
MIN_POR_CATEGORIA = 4
# Decisão 2: mesmo nome a menos de 200 m conta como um só local
DIST_DUPLICADO_KM = 0.2


def baixar_features(destino=ARQ_OSM_BRUTO):
    """Chama osmnx.features_from_place(LOCALIDADE, TAGS_OSM), salva o bruto em GeoJSON
    e devolve o GeoDataFrame.

    O índice (element, id) do OSMnx vira a coluna `osm_id` no formato "node/123".
    Colunas com listas ou dicionários (por exemplo `nodes` dos ways) viram texto,
    porque o GeoJSON só aceita valores simples nas propriedades.
    """
    import osmnx as ox

    ox.settings.cache_folder = str(RAIZ / "cache")
    bruto = ox.features_from_place(LOCALIDADE, TAGS_OSM)

    bruto = bruto.reset_index()
    bruto.insert(0, "osm_id", bruto["element"] + "/" + bruto["id"].astype(str))
    bruto = bruto.drop(columns=["element", "id"])
    composto = (list, dict, set, tuple)
    for col in bruto.columns.drop("geometry"):
        bruto[col] = bruto[col].map(lambda v: str(v) if isinstance(v, composto) else v)
    bruto = bruto.sort_values("osm_id").reset_index(drop=True)

    destino.parent.mkdir(parents=True, exist_ok=True)
    bruto.to_file(destino, driver="GeoJSON")
    return bruto


def preparar_pois(bruto) -> pd.DataFrame:
    """Filtra locais com nome, define a categoria, calcula o ponto representativo dos
    polígonos, remove duplicados e seleciona N_LOCAIS pela regra da decisão 1.

    Devolve um DataFrame com as colunas COLUNAS_POIS, do mais próximo ao mais distante
    do CENTRO. As contagens do D4 ficam em `df.attrs["contagens"]`.
    """
    cont = {"retornados": len(bruto)}
    cont["por_geometria"] = bruto.geometry.geom_type.value_counts().sort_index().to_dict()

    df = bruto.copy()
    df["categoria"] = df.apply(_categoria, axis=1)
    cont["por_categoria"] = df["categoria"].value_counts(dropna=False).sort_index().to_dict()
    df = df[df["categoria"].notna()]

    df["nome"] = df["name"].where(df["name"].notna(), "").astype(str).str.strip()
    cont["sem_nome"] = int((df["nome"] == "").sum())
    df = df[df["nome"] != ""]

    # Decisão 3: representative_point() fica sempre dentro do polígono
    ponto = df.geometry.representative_point()
    df = df.assign(lat=ponto.y, lon=ponto.x)
    df["dist_km"] = [haversine_km(*CENTRO, la, lo) for la, lo in zip(df["lat"], df["lon"])]

    # Ordem total e determinística: prioridade da categoria, depois osm_id
    df["prio"] = df["categoria"].map(CATEGORIAS.index)
    df = df.sort_values(["prio", "osm_id"]).reset_index(drop=True)
    manter = []
    for i, r in df.iterrows():
        dup = any(
            df.at[j, "nome"].casefold() == r["nome"].casefold()
            and haversine_km(r["lat"], r["lon"], df.at[j, "lat"], df.at[j, "lon"]) < DIST_DUPLICADO_KM
            for j in manter
        )
        if not dup:
            manter.append(i)
    cont["duplicados"] = len(df) - len(manter)
    df = df.loc[manter].sort_values(["dist_km", "osm_id"])

    # Decisão 1: os MIN_POR_CATEGORIA mais próximos de cada categoria, completando com os mais próximos
    escolhidos = df.groupby("categoria", sort=False).head(MIN_POR_CATEGORIA)
    resto = df.drop(escolhidos.index).head(max(0, N_LOCAIS - len(escolhidos)))
    sel = pd.concat([escolhidos, resto]).sort_values(["dist_km", "osm_id"]).head(N_LOCAIS)
    cont["selecionados"] = len(sel)
    cont["selecionados_por_categoria"] = sel["categoria"].value_counts().sort_index().to_dict()

    out = pd.DataFrame(sel[COLUNAS_POIS]).reset_index(drop=True)
    out.attrs["contagens"] = cont
    return out


def _categoria(linha):
    """Primeira categoria de CATEGORIAS presente nas tags consultadas (valores "a;b" contam
    todos, mas só na chave de TAGS_OSM: tourism=park não é leisure=park)."""
    tags = set()
    for chave, aceitos in TAGS_OSM.items():
        v = linha.get(chave)
        if isinstance(v, str):
            tags.update(t.strip() for t in v.split(";") if t.strip() in aceitos)
    return next((c for c in CATEGORIAS if c in tags), None)


def carregar_pois(caminho=ARQ_POIS) -> pd.DataFrame:
    """Lê data/pois.csv e valida as colunas."""
    df = pd.read_csv(caminho, dtype={"osm_id": str, "nome": str, "categoria": str})
    if list(df.columns) != COLUNAS_POIS:
        raise ValueError(f"{caminho}: colunas {list(df.columns)}, esperado {COLUNAS_POIS}")
    return df
