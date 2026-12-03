"""Casos A3, A4 e A8 para otimizar.otimizar() com locais fictícios (I2). Dono: Integrante 4."""
import math

import pytest

from roteiro.contratos import (
    COLUNAS_ROTEIRO,
    DURACAO_VISITA_MIN,
    EntradaInvalida,
)
from roteiro.otimizar import otimizar
from roteiro.problema import Cenario

PARTIDA_FORTALEZA = (-3.7275, -38.5275)  # Praça do Ferreira

# Locais fictícios compatíveis com contratos.COLUNAS_POIS, próximos ao centro de Fortaleza.
POIS_FICTICIOS = [
    {"osm_id": "node/1", "nome": "Museu Fictício Norte", "categoria": "museum", "lat": -3.7245, "lon": -38.5275},
    {"osm_id": "node/2", "nome": "Museu Fictício Leste", "categoria": "museum", "lat": -3.7275, "lon": -38.5245},
    {"osm_id": "way/3", "nome": "Atração Fictícia Centro", "categoria": "attraction", "lat": -3.7255, "lon": -38.5255},
    {"osm_id": "way/4", "nome": "Parque Fictício Sul", "categoria": "park", "lat": -3.7305, "lon": -38.5275},
    {"osm_id": "way/5", "nome": "Parque Fictício Oeste", "categoria": "park", "lat": -3.7275, "lon": -38.5305},
]

PREFS_NEUTRAS = {"museum": 3, "attraction": 3, "park": 3}
PREFS_MUSEUS = {"museum": 5, "attraction": 1, "park": 1}
PREFS_PARQUES = {"museum": 1, "attraction": 1, "park": 5}


def _cenario(
    orcamento: float = 120.0,
    prefs: dict | None = None,
    lat: float = PARTIDA_FORTALEZA[0],
    lon: float = PARTIDA_FORTALEZA[1],
) -> Cenario:
    return Cenario(
        lat_partida=lat,
        lon_partida=lon,
        orcamento_min=orcamento,
        preferencias=PREFS_NEUTRAS if prefs is None else prefs,
    )


def _guloso_referencia(avaliador) -> list:
    """Construção gulosa simples usada enquanto P6 não entra na main."""
    roteiro = []
    tempo_atual = 0.0
    while True:
        melhor = None
        for oid in avaliador.locais:
            if oid in roteiro:
                continue
            for pos in range(len(roteiro) + 1):
                candidato = roteiro[:pos] + [oid] + roteiro[pos:]
                _, tempo, viavel = avaliador.avaliar(candidato)
                if not viavel:
                    continue
                razao = avaliador.preferencia[oid] / (tempo - tempo_atual)
                if melhor is None or razao > melhor[0]:
                    melhor = (razao, candidato, tempo)
        if melhor is None:
            return roteiro
        _, roteiro, tempo_atual = melhor


# --- Caso A8: entradas inválidas ------------------------------------------
@pytest.mark.parametrize("lat,lon", [(0.0, 0.0), (-23.5505, -46.6333), (-5.17, -40.67)])
def test_a8_coordenada_fora_de_fortaleza(lat, lon):
    with pytest.raises(EntradaInvalida, match="Fortaleza"):
        otimizar(_cenario(lat=lat, lon=lon), "guloso", pois=POIS_FICTICIOS)


@pytest.mark.parametrize("lat,lon", [(math.nan, -38.52), (-3.72, math.inf), (True, -38.52)])
def test_a8_coordenada_nao_numerica_ou_infinita(lat, lon):
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(lat=lat, lon=lon), "guloso", pois=POIS_FICTICIOS)


@pytest.mark.parametrize("orcamento", [0, -10, -120.0, math.nan, True])
def test_a8_orcamento_invalido(orcamento):
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(orcamento=orcamento), "guloso", pois=POIS_FICTICIOS)


@pytest.mark.parametrize("valor_invalido", [0, 6, -1, 2.5, True, "5"])
def test_a8_preferencia_fora_de_1_a_5(valor_invalido):
    prefs = {"museum": valor_invalido, "attraction": 3, "park": 3}
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(prefs=prefs), "guloso", pois=POIS_FICTICIOS)


def test_a8_preferencia_faltando_ou_tipo_invalido():
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(prefs={"museum": 4, "park": 2}), "guloso", pois=POIS_FICTICIOS)
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(prefs=[5, 3, 1]), "guloso", pois=POIS_FICTICIOS)


def test_a8_metodo_semente_e_max_avaliacoes_invalidos():
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(), "busca_aleatoria", pois=POIS_FICTICIOS)
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(), "tempera", semente="42", pois=POIS_FICTICIOS)
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(), "tempera", semente=0, max_avaliacoes=0, pois=POIS_FICTICIOS)


def test_a8_lista_de_pois_vazia():
    with pytest.raises(EntradaInvalida):
        otimizar(_cenario(), "guloso", pois=[])


# --- Caso A3: orçamento insuficiente --------------------------------------
def test_a3_orcamento_insuficiente_devolve_vazio_e_explicacao():
    res = otimizar(_cenario(orcamento=25.0), "guloso", pois=POIS_FICTICIOS)
    assert res["visitas"] == []
    assert res["utilidade"] == 0.0
    assert res["tempo_total_min"] == 0.0
    assert res["retorno_min"] == 0.0
    assert res["viavel"] is True
    assert res["avaliacoes"] == 0
    assert "Faltam" in res["explicacao"]
    assert "Atração Fictícia Centro" in res["explicacao"]


# --- Caso A4: preferências alteram o roteiro e contrato da resposta -------
def test_a4_preferencias_alteram_o_roteiro(monkeypatch):
    monkeypatch.setattr("roteiro.guloso.construir", _guloso_referencia)

    res_museus = otimizar(
        _cenario(orcamento=90.0, prefs=PREFS_MUSEUS),
        "guloso",
        pois=POIS_FICTICIOS,
    )
    res_parques = otimizar(
        _cenario(orcamento=90.0, prefs=PREFS_PARQUES),
        "guloso",
        pois=POIS_FICTICIOS,
    )

    ids_museus = [v["osm_id"] for v in res_museus["visitas"]]
    ids_parques = [v["osm_id"] for v in res_parques["visitas"]]

    assert ids_museus and ids_parques
    assert ids_museus != ids_parques
    assert all(v["categoria"] == "museum" for v in res_museus["visitas"])
    assert all(v["categoria"] == "park" for v in res_parques["visitas"])
    assert res_museus["utilidade"] == pytest.approx(sum(v["preferencia"] for v in res_museus["visitas"]))
    assert res_parques["utilidade"] == pytest.approx(sum(v["preferencia"] for v in res_parques["visitas"]))


def test_formato_resposta_e_colunas_roteiro(monkeypatch):
    monkeypatch.setattr("roteiro.guloso.construir", _guloso_referencia)

    cenario_dict = {
        "lat_partida": PARTIDA_FORTALEZA[0],
        "lon_partida": PARTIDA_FORTALEZA[1],
        "orcamento_min": 120.0,
        "preferencias": PREFS_MUSEUS,
    }
    res = otimizar(cenario_dict, "guloso", pois=POIS_FICTICIOS)

    assert set(res.keys()) == {
        "visitas",
        "utilidade",
        "tempo_total_min",
        "retorno_min",
        "viavel",
        "avaliacoes",
        "tempo_execucao_s",
        "explicacao",
    }
    assert res["viavel"] is True
    assert res["avaliacoes"] > 0
    assert res["tempo_execucao_s"] >= 0.0
    assert res["visitas"]

    for esperado_ordem, visita in enumerate(res["visitas"], start=1):
        assert list(visita.keys()) == COLUNAS_ROTEIRO
        assert visita["ordem"] == esperado_ordem
        assert visita["saida_min"] == pytest.approx(visita["chegada_min"] + DURACAO_VISITA_MIN)

    ultima_saida = res["visitas"][-1]["saida_min"]
    assert res["tempo_total_min"] == pytest.approx(ultima_saida + res["retorno_min"])
    assert res["tempo_total_min"] <= 120.0 + 1e-6


@pytest.mark.parametrize(
    "metodo,alvo_patch",
    [
        ("subida_reinicios", "roteiro.subida_encosta.subida_com_reinicios"),
        ("tempera", "roteiro.tempera.tempera_simulada"),
    ],
)
def test_desempacota_retorno_tupla_dos_metodos_estocasticos(monkeypatch, metodo, alvo_patch):
    def _fake_busca(avaliador, rng, max_avaliacoes, **_kwargs):
        candidato = [avaliador.locais[0]]
        avaliador.avaliar(candidato)
        return candidato, [float(avaliador.preferencia[candidato[0]])]

    monkeypatch.setattr(alvo_patch, _fake_busca)
    res = otimizar(_cenario(orcamento=120.0), metodo, semente=100, max_avaliacoes=50, pois=POIS_FICTICIOS)

    assert [v["osm_id"] for v in res["visitas"]] == ["node/1"]
    assert res["avaliacoes"] == 1
    assert res["viavel"] is True


def _carregar_modulo_app():
    import importlib.util
    from roteiro import contratos

    pytest.importorskip("pandas")
    pytest.importorskip("pydeck")
    pytest.importorskip("streamlit")

    spec = importlib.util.spec_from_file_location("app_streamlit_test", contratos.RAIZ / "app" / "app.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_i5_csv_roteiro_vazio_preserva_cenario():
    import io
    import pandas as pd

    app_mod = _carregar_modulo_app()
    cen = _cenario(orcamento=20.0, prefs=PREFS_MUSEUS)
    res_vazio = otimizar(cen, "guloso", pois=POIS_FICTICIOS)
    assert res_vazio["visitas"] == []

    csv_bytes = app_mod.roteiro_para_csv(res_vazio, cen, "tempera", semente=100)
    df = pd.read_csv(io.BytesIO(csv_bytes), encoding="utf-8-sig")

    assert len(df) == 1
    assert list(df.columns)[: len(COLUNAS_ROTEIRO)] == COLUNAS_ROTEIRO
    assert df.loc[0, "metodo"] == "tempera"
    assert int(df.loc[0, "semente"]) == 100
    assert df.loc[0, "lat_partida"] == pytest.approx(cen.lat_partida)
    assert df.loc[0, "lon_partida"] == pytest.approx(cen.lon_partida)
    assert df.loc[0, "orcamento_min"] == pytest.approx(20.0)
    assert int(df.loc[0, "pref_museum"]) == PREFS_MUSEUS["museum"]
    assert int(df.loc[0, "pref_attraction"]) == PREFS_MUSEUS["attraction"]
    assert int(df.loc[0, "pref_park"]) == PREFS_MUSEUS["park"]


def test_i4_resumir_vencedor_desempate_por_avaliacoes():
    app_mod = _carregar_modulo_app()
    base = {"visitas": [{"osm_id": "node/1"}], "utilidade": 10.0, "tempo_total_min": 80.5, "viavel": True}
    resultados = {
        "guloso": {**base, "avaliacoes": 15},
        "subida_reinicios": {**base, "avaliacoes": 500},
        "tempera": {**base, "avaliacoes": 120},
    }

    vencedor, resumo = app_mod.resumir_vencedor(resultados)
    assert vencedor == "guloso"
    assert "mais rápido" not in resumo
    assert "avaliações" in resumo
    assert "15" in resumo and "120" in resumo


def test_i4_resumir_vencedor_empate_completo():
    app_mod = _carregar_modulo_app()
    base = {
        "visitas": [{"osm_id": "node/1"}],
        "utilidade": 12.0,
        "tempo_total_min": 95.0,
        "avaliacoes": 200,
        "viavel": True,
    }
    resultados = {
        "subida_reinicios": dict(base),
        "tempera": dict(base),
    }

    vencedor, resumo = app_mod.resumir_vencedor(resultados)
    assert vencedor == "subida_reinicios"
    assert "Empate completo" in resumo
    assert "12" in resumo and "95.0 min" in resumo and "200" in resumo


def test_i6_historico_salva_lista_e_exporta(tmp_path, monkeypatch):
    import json
    from roteiro import contratos, persistencia

    app_mod = _carregar_modulo_app()
    monkeypatch.setattr(contratos, "ARQ_BANCO", tmp_path / "i6_historico.db")

    cen = _cenario(orcamento=120.0, prefs=PREFS_MUSEUS)
    res_g = otimizar(cen, "guloso", pois=POIS_FICTICIOS)
    id_g = app_mod.registrar_execucao_no_banco(cen, "guloso", None, res_g)

    res_t = otimizar(cen, "tempera", semente=100, max_avaliacoes=100, pois=POIS_FICTICIOS)
    id_t = app_mod.registrar_execucao_no_banco(cen, "tempera", 100, res_t)

    registros = persistencia.listar_execucoes()
    assert [r["id"] for r in registros] == [id_t, id_g]
    assert registros[0]["entrada"]["metodo"] == "tempera"
    assert registros[0]["entrada"]["semente"] == 100
    assert registros[0]["parametros"]["t_inicial"] == contratos.PARAMS_TEMPERA["t_inicial"]
    assert registros[1]["parametros"] == {}

    exportado = json.loads(app_mod.exportar_historico_json_bytes().decode("utf-8"))
    assert exportado == registros
