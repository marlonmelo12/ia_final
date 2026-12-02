"""Casos A9 e A10 (20 locais distintos, ponto representativo). Dono: Integrante 1."""
import geopandas as gpd
import pytest
from shapely.geometry import Point, Polygon

from roteiro.contratos import ARQ_POIS, CATEGORIAS, COLUNAS_POIS, N_LOCAIS
from roteiro.dados import CENTRO, carregar_pois, preparar_pois

LAT, LON = CENTRO
# Polígono em "U" (côncavo): o centroide cai no vão, fora da área do parque
U = Polygon([(LON, LAT), (LON + .004, LAT), (LON + .004, LAT + .004), (LON + .003, LAT + .004),
             (LON + .003, LAT + .001), (LON + .001, LAT + .001), (LON + .001, LAT + .004),
             (LON, LAT + .004)])


def _gdf(linhas):
    return gpd.GeoDataFrame(linhas, geometry="geometry", crs="EPSG:4326")


def _no(i, nome, dlat, tourism=None, leisure=None):
    return {"osm_id": f"node/{i}", "name": nome, "tourism": tourism, "leisure": leisure,
            "geometry": Point(LON, LAT + dlat)}


def test_a10_ponto_representativo_dentro_do_poligono():
    assert not U.contains(U.centroid)  # sem isso o teste não provaria nada
    pois = preparar_pois(_gdf([{"osm_id": "way/1", "name": "Parque U", "tourism": None,
                                "leisure": "park", "geometry": U}]))
    assert U.contains(Point(pois.at[0, "lon"], pois.at[0, "lat"]))


def test_filtra_sem_nome_categoria_e_duplicados():
    pois = preparar_pois(_gdf([
        _no(1, "Museu A", 0.001, tourism="museum"),
        _no(2, None, 0.002, tourism="museum"),
        _no(3, "  ", 0.002, leisure="park"),
        _no(4, "Praça X", 0.003, tourism="attraction", leisure="park"),  # prioridade: attraction
        _no(5, "praça x", 0.0031, leisure="park"),                      # duplicado (< 200 m)
        _no(6, "Praça X", 0.05, leisure="park"),                        # mesmo nome, ~5,5 km
        _no(7, "Mirante", 0.004, tourism="viewpoint;park"),             # sem categoria válida
    ]))
    assert pois["osm_id"].tolist() == ["node/1", "node/4", "node/6"]
    assert pois["categoria"].tolist() == ["museum", "attraction", "park"]
    c = pois.attrs["contagens"]
    assert (c["sem_nome"], c["duplicados"], c["selecionados"]) == (2, 1, 3)


def test_selecao_garante_minimo_por_categoria_e_e_deterministica():
    # 30 parques perto do centro e 4 museus longe: os museus entram pelo mínimo de 4
    linhas = [_no(i, f"Parque {i}", 0.001 * i, leisure="park") for i in range(30)]
    linhas += [_no(100 + i, f"Museu {i}", 0.1 + 0.001 * i, tourism="museum") for i in range(4)]
    pois = preparar_pois(_gdf(linhas))
    assert len(pois) == N_LOCAIS
    assert (pois["categoria"] == "museum").sum() == 4
    assert pois.equals(preparar_pois(_gdf(linhas[::-1])))


@pytest.mark.skipif(not ARQ_POIS.exists(), reason="data/pois.csv ainda não gerado")
def test_a9_pois_csv_versionado():
    pois = carregar_pois()
    assert list(pois.columns) == COLUNAS_POIS
    assert 0 < len(pois) <= N_LOCAIS
    assert pois["osm_id"].is_unique
    assert pois["nome"].str.strip().ne("").all()
    assert pois["categoria"].isin(CATEGORIAS).all()
    # caixa larga em torno de Fortaleza
    assert pois["lat"].between(-3.90, -3.68).all() and pois["lon"].between(-38.65, -38.40).all()
